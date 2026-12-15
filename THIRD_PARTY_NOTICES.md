# Licensing and third-party notices

Copyright (c) 2026 Taha Deab for project-owned code. The current project
source is offered under **AGPL-3.0-only**; see [LICENSE](LICENSE).
Previously distributed versions made available under MIT retain their
original grant; the [historical MIT notice](docs/licenses/legacy-mit.txt)
is preserved verbatim. This change does not relicense upstream code or
model weights.

## Default inference stack

- **Ultralytics YOLO**: [upstream AGPL-3.0 license](https://github.com/ultralytics/ultralytics/blob/main/LICENSE).
  Installed as a runtime dependency, not reissued under this repository's terms.
- **Stock YOLOv8n and YOLO11n weights**: the [model manifest](models/manifest.yaml)
  records upstream download locations and AGPL-3.0 notices. Downloading a
  weight at runtime does not change its terms.
- **OpenCV Python wheels**: preserve the exact wheel notices. The
  [upstream packaging notes](https://github.com/opencv/opencv-python/blob/4.x/README.md#licensing)
  distinguish MIT packaging scripts, Apache-2.0 OpenCV and LGPL-licensed FFmpeg.

## Distribution and hosted operation

If distributing a build or container, verify the resolved dependencies,
base image, native libraries and assets for that artifact. Preserve their
license texts and notices, and provide the Corresponding Source when required.
For a modified network-accessible version, offer its Corresponding Source to
remote users as required by [AGPL section 13](LICENSE). This overview is not an
exhaustive SBOM, a third-party license grant, or compliance certification for a
published artifact.
