LipiArc  |  Windows 11 x64  |  1.1

FIRST OPEN
1. If the original combined LocalAI controller is running, choose Exit in its lab tab once. Let any active training finish first. Exit can also stop chat services it originally started. Do not delete your old folders.
2. Extract this ZIP to D:\ or another writable location. Open the LipiArc folder. Run only the launcher you want. No administrator rights are needed.

Start-Lab.cmd     Training dashboard and particles only    http://127.0.0.1:3004
Start-Chat.cmd    Ollama and Open WebUI only              http://127.0.0.1:3001

For both, double-click both files in either order. Each opens its own tab in LibreWolf, or in your default browser if LibreWolf is unavailable. Keep any active launcher windows open. You can close one service without stopping the other.
The lab starts with a recorded example. To start a real run, select a model and click Start practice or Start training. No training or model download starts by itself.

STOPPING
Lab: use Pause, Resume and Stop for a training run. Power off stops work while keeping a small controller available for Power on. Exit also closes the controller. Chat remains independent.
Chat: when the launcher starts a service it keeps a console open. Press Enter there when you want to stop only the services that window started. If both were already running, it simply opens the chat tab and exits. Closing a browser tab does not stop a server.

YOUR FIRST TEXT RUN
Select Qwen3-1.7B. If offered, click Set up tools for a one-time CPU Python installation. Click Get model while online to retrieve the pinned base from https://huggingface.co/Qwen/Qwen3-1.7B. It is about 4.08 GB, needs no account, and partial files can be retried. Keep at least 6 GB of disk free for this model, more if installing packages. The downloader checks the files against the included manifest.
Open Review examples. Check the replies, fix any language mistakes and save. The 10 supplied pairs are synthetic. Leave 2 or more training examples and 1 to 8 distinct validation examples. Keep related examples in the same group. Replies should use Latin letters. Real names, numbers and confidential records do not belong in this practice set.
Press Start training. The entire run uses the CPU and may take minutes or longer. Close other heavy applications if memory is tight. You can disconnect internet for local training after setup. The weight files are read locally with remote model code disabled. The app never publishes or uploads training examples.
Each run begins with the unmodified base. The latest and best LoRA checkpoints go to a timestamped subfolder under runs. Only small adapter weights are saved. The best can be step 0 if training does not improve validation loss. The generated sample comes from the final adapter and can be cut off at 28 tokens. The Qwen3-1.7B lab is separate from Open WebUI chat. It does not install a model into Ollama or replace your existing chat model.
January 2027 decision: keep testing 1.7B. Before moving to 8B, compare a fresh independent set of messages, peak memory, latency and error types. This version does not download or train 8B.

BUTTONS
Pause waits for a safe point. Resume continues the same run. Stop ends the run and keeps completed files. A stopped download can resume. A stopped training run is not automatically resumed. The Runs button opens the current run or the runs folder. Replay moves through recorded steps and does not rewind training.
Orbit rotates the graphic. Flow animates decorative particles. Focus highlights a chosen unit. Click on a bright dot, drag to rotate, scroll to zoom and press Escape to leave the expanded view. Lower Particles to reduce CPU load. Dark or light dots do not measure intelligence. For the practice demo, validation loss is calculated on independent points. For Qwen it uses held-out example replies as explained in Guide.


FOLDERS AND SERVICES
The new project keeps its own examples, logs and training runs in LipiArc. An existing, complete Qwen3-1.7B installation in a sibling LocalAI\models folder can be reused in place. New downloads go to LipiArc\models. If you edited the old training examples, keep the original folder. To use them here, close the lab, back up both data folders and copy only your previous data\examples.json to LipiArc\data\examples.json. The example training pairs are otherwise created fresh.
Keep existing installations. The lab can use D:\NeuralObservatory\.venv for CPU PyTorch and Transformers. With Python 3.12 x64, Set up tools can install missing packages under LipiArc\runtime. Do not move an installed virtual environment.
The chat launcher reuses Ollama on 11434 and Open WebUI on 3001 if already running. Otherwise it uses D:\OpenWebUI\data-local-chat and the existing Open WebUI installation. If a program cannot be found, a Windows file picker can help select it. Running the same chat database on two ports at once is best avoided. Chat requests offline settings for services it starts. It does not change firewall rules or settings of existing processes.
Use the separate console titles to distinguish Lab and Chat. Service logs are under logs. The lab's Files and connection help section includes a LibreWolf picker. Keep examples, local paths, logs and model files private.
