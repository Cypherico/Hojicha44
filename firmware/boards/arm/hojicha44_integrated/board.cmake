# These images are programmed at 0x0 over SWD.
board_runner_args(jlink "--device=nRF52840_xxAA" "--speed=1000")
include(${ZEPHYR_BASE}/boards/common/nrfjprog.board.cmake)
include(${ZEPHYR_BASE}/boards/common/jlink.board.cmake)
