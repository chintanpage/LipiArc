# LipiArc

Two independent Windows launchers for a local Gujlish training lab and an existing Open WebUI chat installation.

| Double-click | What opens | Address |
| --- | --- | --- |
| `Start-Lab.cmd` | Training controls and the 3D activation viewer | [Lab](http://127.0.0.1:3004) |
| `Start-Chat.cmd` | Ollama and Open WebUI | [Chat](http://127.0.0.1:3001) |

Run both in either order for simultaneous use. Lab power controls only the training task. To stop chat services started by the chat launcher, press Enter in its console.

## Getting started

Download [the current source ZIP](https://github.com/chintanpage/LipiArc/archive/refs/heads/main.zip) and extract it to a writable folder. Open the folder containing both launchers.

Use Windows 11 with Python 3.12 x64. Chat needs an existing local Ollama and Open WebUI setup. Lab can start independently. See [the setup guide](README.txt) for paths, how to keep old files, and troubleshooting.

The first view is a recorded eight-step CPU run. Choose Practice for a small classifier or Qwen3-1.7B for a separate text adapter. Training runs only on request. Bright dots are sampled activations and the brain outline is illustrative. This lab does not modify the chat model.

## Source and privacy

The source includes synthetic training pairs, sample telemetry, and a pinned download manifest for [Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B). The base model uses Apache 2.0 and is downloaded separately. The source download includes the recorded measurements. It excludes trained weights and local settings. The Git ignore rules exclude the local model store, runs, logs, Python environment, configured application paths and edited examples. Review staged files before sharing. A ZIP of a folder after use can contain private data.


## Check the source

Run `python -m unittest discover -v` from this folder using Python 3.12. CI exercises example validation, recorded telemetry, the offline lab, power controls and service ownership on Windows and Linux. These checks use no cloud account, model downloads or active training. A successful check does not measure language quality.

## What to measure

The eight training examples and two held-out replies provide a pipeline check. For an evaluation, keep new conversations separate from training, compare the original model with the saved adapter on the same questions, and review the responses for meaning, quantity and language. The recorded training curve alone cannot establish that a model is ready for use.
