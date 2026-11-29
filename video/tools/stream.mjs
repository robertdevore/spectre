/** Same HyperFrames producer, with one capture worker and streamed encoding. */
import {mkdir, statfs} from "node:fs/promises";
import {fileURLToPath,pathToFileURL} from "node:url";
import {resolve,dirname} from "node:path";

const [engine, chrome] = process.argv.slice(2);
if (!engine || !chrome) throw new Error("Pass the HyperFrames 0.9.106 producer module and Chrome executable.");
const projectDir = fileURLToPath(new URL("..",import.meta.url));
const outputPath = resolve(projectDir,"dist/spectre-render.mp4");
const {bavail,bsize} = await statfs(projectDir);
if (bavail*bsize < 350 * 1024 ** 2) throw new Error("Streaming export needs at least 350 MiB of available scratch space.");
await mkdir(dirname(outputPath),{recursive:true});
process.env.PRODUCER_HEADLESS_SHELL_PATH = chrome;
process.env.HYPERFRAMES_EXTRACT_CACHE_DIR = "off";
const producer = await import(pathToFileURL(resolve(engine)));
const engineConfig = producer.resolveConfig({browserGpuMode:"hardware",forceScreenshot:true});
const request = producer.createRenderRequest({
  projectDir,outputPath,engineConfig,
  options:{fps:{num:30,den:1},quality:"standard",format:"mp4",workers:1,videoFrameFormat:"jpg",
    useGpu:false,hdrMode:"force-sdr",strictness:"strict"},
});
const job = producer.createRenderJob(producer.renderConfigFromRequest(request,{
  logger:producer.createConsoleLogger("info"),allowOutsideProjectAssets:false,includeOutsideScripts:false,
}));
let last = 0;
await producer.executeRenderJob(job,projectDir,outputPath,(progress,message) => {
  if(Date.now()-last>=2000 || progress.progress===1) {
    console.log(JSON.stringify({progress:progress.progress,stage:message}));
    last=Date.now();
  }
});
console.log(outputPath);
