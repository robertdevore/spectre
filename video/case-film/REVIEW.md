# Case 014 delivery verification

The finished film shows the actual processing sweep, two detected faces, operator selection, an authorized case-registry comparison, and the recorded review. The continuous browser take uses its original timing. An editorial center crop closes in on the two faces during detection. Narration and title cards tell the case without a demonstration banner.

The verified API sequence returned two detections, then Adrian Rook as the top candidate for Face 1 with a raw similarity score of 0.9701, then a confirmed manual review. The source take's scan began at 1.133 seconds, the two detections appeared at 1.965, and the candidate appeared at 6.774. See `assets/case-timing.json` for all marks.

HyperFrames passed lint, runtime, layout, motion and audio checks. Visual checks on the encoded film showed the sweep at several points, both face boxes, the review state and both title cards. Full picture and audio decoding passed on both delivery files. Both have 611 frames at 30 fps, AAC stereo, and selectable English captions. The master measured −16.96 LUFS integrated and −1.73 dBTP. Audio audition was unavailable in the verification environment.

| Delivery | SHA-256 |
| --- | --- |
| 1080p | `4ae65e291d8c15219d4eca696f5878a7d5f02e9d23e64ade2b5c10c6916decb9` |
| 480p | `05c3e38e06705916301fe40bf232009e5c74c59fd373048e4cba2278057a43aa` |
