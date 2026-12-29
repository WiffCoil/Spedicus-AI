# How Spedicus learns

There are three levels. The first two work now. The third has a script, but has not been tried on a real model yet.

## 1. Knowledge: works now

Ask it to study something ("Study how to look after oak trees"). It searches, reads up to
four pages and saves notes with their sources in `Spedicus-Library`. It searches those notes
in later chats. You can add your own files to the folder.

This does not change the model. It is like giving it a book to look things up in, which is
quicker than training, easy to correct, and shows where a fact came from. Notes can still be
wrong, because web pages and small models both make mistakes.

## 2. Corrections: works now

Under each answer are two buttons.

- **Not right** asks what to do differently. Spedicus remembers what you type in every later chat.
- **Good answer** saves the conversation as an example for level 3.

Both are stored in `.spedicus/feedback.jsonl` in your home folder. They stay on your PC, and
can include text from files it read.

## 3. Training the model itself: a script, not yet tried on a real model

Fine-tuning changes the model using your good examples. It can teach a style or a habit. It
is a poor way to teach facts; use the library for those. It can also make a model worse, and
nobody can promise you beforehand which it will be. That is why the exam comes last.

You start it yourself, and it asks you to type yes. Spedicus never trains itself. A model that
learns from its own unchecked answers tends to pick up its own mistakes, so your buttons decide
what counts as good.

### What you need

- **Examples.** A few hundred good answers. Below 200 the script refuses, because training on a
  handful usually makes a model worse. `--anyway` overrules it.
- **An NVIDIA graphics card**, RTX 30 series or newer. The script expects to need about this much memory.
  These are careful guesses, not measurements:

  | Model | In full | Squeezed to 4 bits |
  | --- | --- | --- |
  | `qwen3.5:2b` | 8 GB | 6 GB |
  | `qwen3.5:4b` | 14 GB | 9 GB |
  | `qwen3.5:9b` | 26 GB | 14 GB |
  | `qwen3.5:27b` | 64 GB | 30 GB |

  It uses the full form if that fits. Unsloth, who make training tools, advise against the squeezed form for
  Qwen3.5, so expect less of it.
- **Python 3.11 or newer** and several large packages. The script shows the commands. It installs nothing itself.
- **Disk space**: about 32 GB for `qwen3.5:4b`. The original model is downloaded from Hugging
  Face, because Ollama's squeezed copy cannot be trained.

### How to do it

1. `python scripts/export_training.py` collects your good answers. It leaves out conversations
   that go on from an answer you marked as wrong. **Read through the file** and delete lines you do not want learned.
2. `python scripts/train_agent.py --check` looks at the examples, the card, the packages and the
   disk, and says plainly what is in the way. It trains, downloads and changes nothing.
3. `python scripts/train_agent.py` does the same and then trains. This takes hours. Close Spedicus first.
4. It ends with the exact commands for the rest, and saves them in `NEXT-STEPS.txt`: turn the result
   into a file for Ollama, add it **under a new name**, and compare both with the exam:

   ```
   python scripts/exam.py --model qwen3.5:4b --repeat 3
   python scripts/exam.py --model spedicus-own-4b --repeat 3
   ```

   Use the new one only if it scores at least as well: `python Spedicus.py --model spedicus-own-4b`. A
   difference of one or two jobs can be chance. The old model is never changed, so you can always go back.

### What the script does

- It writes each example exactly as Ollama puts it in front of the model: the instructions, the
  whole tool list, and the conversation so far. What Spedicus remembers about you is not included.
- Only the model's own replies count as something to learn. It does not learn your messages, the results of tools,
  answers that Spedicus's own check caught as untrue, or actions that failed.
- It holds back about a tenth of the conversations and never learns from them. When the model gets worse at
  those, it stops early and keeps the best version so far. If nothing got better, there is no new model.
- It trains a small addition (LoRA) and then works it into a full copy.

### Why not simply add the LoRA to Ollama

Ollama used to have `ADAPTER` for that. Its guide listed only Llama, Mistral and Gemma, never Qwen, and by
version 0.40 it was removed: Ollama now answers "LoRA adapters are no longer supported". So the
addition is worked into the full model, and llama.cpp turns that into a GGUF file, which Ollama does take.
Two lines in the `Modelfile`, `RENDERER qwen3.5` and `PARSER qwen3.5`, tell Ollama how to write messages and tools for it. Its guide does not
mention them, but its program reads them.

The script only knows the Qwen3.5 family, which Spedicus uses. Other families write tools differently.

### What was tried, and what was not

Tried: the preparation; the text, compared with Ollama's own code; and a complete run on the processor with a tiny
made-up model of the same build, up to and including the conversion to GGUF (with the check of its made-up word list
skipped). Training in the squeezed form ran for a few steps on the processor.

**Not tried:** a real Qwen3.5, a graphics card, Windows, the last squeezing with `llama-quantize`, loading
the result in Ollama, whether it can still look at pictures there, and whether any of it makes Spedicus better.

Sources, read in December 2026:
[Ollama's import guide](https://github.com/ollama/ollama/blob/main/docs/import.mdx) and
[the older one with adapters](https://github.com/ollama/ollama/blob/v0.20.0/docs/import.mdx),
[Qwen3.5 in transformers](https://github.com/huggingface/transformers/blob/main/docs/source/en/model_doc/qwen3_5.md),
[4-bit training in PEFT](https://github.com/huggingface/peft/blob/main/docs/source/developer_guides/quantization.md),
[bitsandbytes on Windows](https://github.com/bitsandbytes-foundation/bitsandbytes/blob/main/docs/source/installation.mdx),
[llama.cpp's quantize guide](https://github.com/ggml-org/llama.cpp/blob/master/tools/quantize/README.md).
