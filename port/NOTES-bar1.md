# BAR1 window and the desktop crashes (2 Dec 2026)

## State / next steps

- **Closed 2 Dec 05:05.** Unreal is not the cause. The GPU hold is lifted (the hold file is kept as
  `~/.local/state/ward-programme/unreal-slice/held/GPU_HOLD.lifted-20261202T0510`).
- Evidence: `unreal/evidence/port/20261202/bar1/` (`bar1-1hz.log` = 1 Hz samples with MARK lines, 00:43 to 05:02;
  `maps-*.log` = per-process GPU mappings every 5 s; `measure.sh`, `summarize.py`, `nvmaps.sh`).
- Open for Carl (his desktop, not changed by any agent): which Chrome tab it is, and what to do about it (below).

## What was measured

| Question | Answer |
| --- | --- |
| Size of the window | 256 MiB (`nvidia-smi -q`, "BAR1 Memory Usage"). Idle desktop: 62 MiB, flat from 01:15 to 05:02 with nothing running. |
| What the packaged Unreal game maps | **12 MiB** (`maps-pkg-launch.log`, `maps-pkg-capture.log`), the same figure as Unreal's own exit dump (heap 2 peak 12.00 MB, three 4 MB blocks). Both runs returned it on exit. |
| What moves the window | One Chrome **renderer** process (pid 21646 on this boot, `--renderer-client-id=17`): 30 MiB of dmabuf mappings when idle, up to **274 MiB** mapped while it was active (00:53 to 01:10). The window read 162 to 191 MiB at those moments and peaked at 209 MiB at about 00:50, with no Unreal GPU job running. |
| Other holders | Hyprland 2 MiB, 1Password's GPU process 1 MiB, Chrome's GPU process 1 MiB. |
| Jobs without a GPU device | Builds, tests, `-nullrhi` passes, packaging and Unity `-nographics` map nothing. The `bar1=` peaks logged for them in `jobs.log` (122, 193, 209) are the Chrome tab moving at the same time. |

Why Unreal's share is small: UE 5.9 puts only `FTempBlockAllocator` blocks in that memory type (4 MB blocks,
`EVulkanAllocationFlags::PreferBAR`, `VulkanMemory.cpp:4869-4875`; uniform-buffer uploads and copies,
`VulkanDevice.cpp:1446-1461`). Descriptor buffers do not use it on an NVIDIA discrete card
(`SupportsDeviceLocalHostVisible()` is true only for AMD or integrated GPUs, `VulkanDevice.cpp:561-574`).

Not measured: the uncooked game (editor binary with `-game`); its run timed out on the job lock (rc 92) behind a Unity
export. It uses the same RHI path, so the same order of size is expected, but that is an expectation.

## The three reboots

17:20, 23:43 and 00:34 on 1-2 Dec all end with `NVRM: dmaAllocMapping_GM107: can't alloc VA space for mapping`, Xid MMU
faults and a Hyprland crash. Two had no project job running. With the tab able to map more than the whole window by
itself, a 12 MiB Unreal job is at most the last straw, never the cause.

## Guard in the wrappers (`~/.local/state/ward-programme/unreal-slice/lib.sh`)

- A GPU job does not start above 150 MiB used (waits up to 10 minutes, then exit 99).
- A running **GPU** job is killed above 215 MiB. Jobs without a GPU device are no longer held back or killed for
  this (changed 2 Dec 05:05: killing them frees nothing).
- `jobs.log` records `bar1=before>peak>after` for every job.
- A file `GPU_HOLD` in that folder still stops all GPU jobs with exit 88 if a hold is ever needed again.

## For Carl

The tab can be named in Chrome's own task manager (Chrome menu, More tools, Task manager: the row whose process ID
matched the renderer above; the pid changes after a Chrome restart). Options, none applied:

1. Close or reload that tab when it is not needed, especially before a long agent run.
2. If it is a page with video, a canvas or WebGL, switching off "Use graphics acceleration when available" in Chrome
   removes Chrome's use of the window altogether, at the cost of slower pages.
3. Leave it: the wrappers keep our jobs out of the way, but they cannot stop Chrome filling the window by itself.
