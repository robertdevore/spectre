"""Reproducible Intel workstation benchmark using only synthetic fixtures."""
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import json
import platform
import statistics
import subprocess
import sys
import tempfile
import time

import psutil
from PIL import Image

from support import ROOT, Station, fixture

sys.path.insert(0, str(ROOT / "native"))
from vision import analyze, webp


def stats(samples):
    return {"n":len(samples),"minimum":round(min(samples),2),
            "median":round(statistics.median(samples),2),"maximum":round(max(samples),2)}


def timed(action):
    started = time.perf_counter()
    result = action()
    return result, (time.perf_counter()-started)*1000


def process_stats(station, future):
    record = json.loads((station.state / "process.json").read_text())
    root = psutil.Process(record["pid"])
    peak = 0
    worker_cpu = 0
    sampled_cpu = []
    while not future.done():
        total = 0
        sampled_cpu.append(psutil.cpu_percent())
        for process in [root, *root.children(recursive=True)]:
            try:
                total += process.memory_info().rss
                if process.pid != root.pid:
                    cpu = process.cpu_times()
                    worker_cpu = max(worker_cpu,cpu.user+cpu.system)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        peak = max(peak,total)
        time.sleep(.02)
    return peak, worker_cpu, round(statistics.mean(sampled_cpu),2) if sampled_cpu else None


def main():
    results = {"dataset":"Four invented adult portraits and transformed copies from fixtures/. No independent captures.",
               "platform":platform.platform(),"python":platform.python_version(),
               "kujo":subprocess.check_output(["kujo","--version"],text=True).strip(),
               "cpu":subprocess.check_output(["sysctl","-n","machdep.cpu.brand_string"],text=True).strip(),
               "host_ram_bytes":psutil.virtual_memory().total}
    import cv2
    results["versions"] = {"opencv":cv2.__version__,"sqlite":__import__("sqlite3").sqlite_version}
    names = ("rook","vale","ash","stone","alternate","probe")
    stages = {}
    with tempfile.TemporaryDirectory(prefix="spectre-bench-") as tmp:
        station = Station(tmp,"demo")
        _, batch_ms = timed(lambda: station.command("seed"))
        _, startup = timed(lambda: station.command("start"))
        try:
            record = json.loads((station.state / "process.json").read_text())
            process = psutil.Process(record["pid"])
            results["idle_server_rss_bytes"] = process.memory_info().rss
            results["launcher_to_authenticated_ready_ms"] = round(startup,2)
            results["fixture_seed_ms"] = round(batch_ms,2)
            results["seed_reference_enrollments_per_min"] = round(240000 / batch_ms,2)
            case = next(case["id"] for case in station.send("cases") if case["title"]=="Synthetic reference validation")
            queries = [timed(lambda: station.send("registry"))[1] for _ in range(12)]
            results["registry_round_trip_ms"] = stats(queries)
            peak = 0
            cpu_seconds = []
            host_cpu = []
            job_results = []
            with ThreadPoolExecutor() as pool:
                for _ in range(6):
                    future = pool.submit(station.job,"probe",scope="case",case_id=case,authorized=True)
                    memory, cpu, machine = process_stats(station,future)
                    peak = max(peak,memory)
                    cpu_seconds.append(cpu)
                    if machine is not None:
                        host_cpu.append(machine)
                    result = future.result()
                    job_results.append(result)
            results["peak_server_plus_worker_rss_bytes"] = peak
            results["worker_cpu_seconds_sampled_lower_bound"] = stats(cpu_seconds)
            results["host_cpu_percent_sampled"] = stats(host_cpu)
            for key in ("decode_ms","detector_load_ms","detect_ms","quality_ms","embed_load_ms","embed_ms","compare_ms"):
                stages[key] = stats([row["summary"][key] for row in job_results])
            stages["job_end_to_end_ms"] = stats([row["milliseconds"] for row in job_results])
            results["stages"] = stages
            storage = station.send("state")["registry"]
            average = storage["encrypted_bytes"] / storage["reference_count"]
            results["storage"] = storage | {"encrypted_bytes_per_reference_mean":round(average,2),
                "projection_one_ref_per_record_bytes":{n:round(n*average) for n in (1000,10000,100000,1000000)}}
            results["fixture_cosine"] = {"known_transformation":job_results[0]["candidates"][0]["score"],
                "scope_size":job_results[0]["evaluated"]}
        finally:
            station.command("stop")

    reference = {name:analyze({"image":fixture(name),"thumbnail_size":224,"thumbnail_quality":95}) for name in names}
    results["thumbnail_candidates"] = []
    import numpy as np
    for width in (96,128,160,224):
        for quality in (55,75,90):
            encoded_sizes = []
            psnr_values = []
            for item in reference.values():
                display = Image.open(BytesIO(b64decode(item["aligned"]))).convert("RGB")
                baseline = display.resize((width,width),Image.Resampling.LANCZOS)
                encoded = webp(baseline,quality)
                decoded = Image.open(BytesIO(encoded)).convert("RGB")
                diff = np.asarray(baseline,dtype=float)-np.asarray(decoded,dtype=float)
                mse = np.mean(diff**2)
                psnr_values.append(float(20*np.log10(255/np.sqrt(mse))))
                encoded_sizes.append(len(encoded))
            results["thumbnail_candidates"].append({"width":width,"webp_quality":quality,
                "bytes":stats(encoded_sizes),"psnr_db_vs_same_size_source":stats(psnr_values)})
    pair_scores = []
    identities = {"rook":0,"alternate":0,"probe":0,"ash":1,"stone":2,"vale":3}
    for i,name in enumerate(names):
        for other in names[i+1:]:
            score = sum(a*b for a,b in zip(reference[name]["vector"],reference[other]["vector"]))
            pair_scores.append((identities[name]==identities[other],score))
    results["verification_pairs"] = {
        "genuine_pairs":sum(a for a,_ in pair_scores),"different_pairs":sum(not a for a,_ in pair_scores),
        "review_threshold":.55,"shortlist_threshold":.39,
        "genuine_below_review":sum(a and score<.55 for a,score in pair_scores),
        "different_above_review":sum(not a and score>=.55 for a,score in pair_scores),
        "pairs_in_inconclusive_band":sum(.39<=score<.55 for _,score in pair_scores),
        "interpretation":"Fixture regression only. Images of one fictional identity are transformed copies."
    }
    print(json.dumps(results,indent=2,sort_keys=True))


if __name__ == "__main__":
    main()
