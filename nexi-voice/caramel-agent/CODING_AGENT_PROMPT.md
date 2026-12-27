# Coding-agent setup prompt

Copy the following prompt verbatim into a coding agent on the target Windows PC:

> Download the complete Hugging Face model repository
> `nexiloopofficial/NEXI-Caramel-Agent` into `$HOME\Caramel-Agent`, including
> the `voices` and `models` directories and Git LFS files. Use Python 3.12 x64. Run
> `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup_windows.ps1`
> from that folder. Then run
> `.venv\Scripts\python.exe .\agent.py --text "How are you?" --voice caramel-female --out .\replies`
> and the same command with `--voice caramel-male`. Verify that non-silent WAV
> files are created. Next run microphone mode with headphones and test speaking
> while a reply is playing. Measure first-audio latency and peak process memory
> using `benchmark.py`. Do not silently substitute another LLM, STT model, or
> voice. Report any errors verbatim.

For lower latency use `--llm balanced`; for the lowest memory use `--llm fast`.
The default quality mode uses the Qwen3 1.7B brain and measured about 2.3 GiB
RAM, 2.3 s median time to first audio on 2 Linux CPU cores, and 1.7 s on 3 cores.
Windows results can differ; report the measurements instead of assuming they match.
