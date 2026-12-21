# USB update proof of concept on the Nordic nRF52840 DK

This experiment targets two development kits representing the central and peripheral hand. It contains no keyboard application, charger control, or production USB identity. Its images are local test outputs with disposable keys. Keep them out of every Hojicha44 manufacturing and firmware release. There is no automatic flash step.

The pinned Zephyr revision is the issued project's revision. Its MCUboot dependency has swap using move, which needs an extra primary erase page. Both compiled maps reserve 64 KiB for MCUboot, 452 KiB for the primary slot, 448 KiB for the secondary, 28 KiB unused and 32 KiB at 0xF8000 for existing settings. The application vector table starts at 0x10200. The linker supplies the 512-byte image-header space, so imgtool signs in place. The test checks that signing does not displace the vector table.

The normal path uses the Zephyr test application's MCUmgr-over-USB CDC ACM transport to stage in the secondary slot. The bootloader validates the signing key and supports test boot and rollback. The explicitly entered bootloader USB recovery path can rewrite the primary slot. This is a rescue path with different interruption behavior. If bootloader recovery is unavailable, use SWD. The sparse DK fallback HEX covers boot and the signed primary image. It contains no writes to settings, although a chip erase would remove settings. Use an address-limited programmer procedure if preserving a settings sentinel.

### Reproduce the build

Use an initialized workspace with the pinned Zephyr project and its standard modules, a working Arm toolchain and Python with MCUboot's imgtool dependencies. The tested build used Arm GNU 13.2.Rel1, west 1.5.0, Python 3.12, imgtool from the pinned checkout and cryptography 46.0.5.

~~~sh
mkdir -p out/usb-updater/boot-source
git -C out/usb-updater/boot-source init
git -C out/usb-updater/boot-source fetch --depth=1 \
  https://github.com/zephyrproject-rtos/mcuboot.git \
  13767d0b72eb14ce42eb8aad1e5a133ef66afc54
git -C out/usb-updater/boot-source checkout --detach FETCH_HEAD
bash experiments/usb-updater/build.sh /path/to/west-workspace \
  out/usb-updater/boot-source "$PWD/out/usb-updater/run"
~~~

The build checks the resolved partition ranges and configuration, actual HEX address ranges, bootloader public keys and both authenticated image versions. The two bootloaders each occupied **55,040 of 65,536 bytes**. The four signed payloads occupied **74,478–74,479 bytes** in the tested pair. Each verified against its hand's key. The other hand's key and changed payloads were rejected. This demonstrates hand isolation and matching image versions at the update boundary. It exercises no Bluetooth split-link traffic.

### Interrupted-swap evidence remains open

The matching upstream bootsim core suite compiled on macOS arm64, but aborted with SIGSEGV during execution. A single rollback case reproduced the abort. A build with primary validation enabled to match the DK image and a separate unoptimized build still aborted. This result leaves interruption and rollback unverified. Retain the failing result and repeat with an independently reviewed supported simulator/toolchain before a DK power-cut campaign.

~~~sh
cd out/usb-updater/boot-source
git submodule update --init ext/mbedtls
cargo test --locked --package bootsim \
  --features sig-ecdsa,swap-move,validate-primary-slot --test core -- --test-threads=1
~~~

### Before using an updated keyboard

Approve the development-kit test in isolation. On each kit verify application CDC ACM and button-entry boot recovery, then stage an image and interrupt USB transfer, flash swap and the first unconfirmed boot. Compare the recovered image and a settings sentinel before and after each case. Verify SWD when neither image boots, including an interrupted programming case. For a later keyboard build, also check product USB identity, supported MCUboot revision, battery isolation and hardware charging defaults, both temporary mixed-version split roles, reconnect and restoration after either half rolls back. A separate reviewed candidate and physical evidence are required before replacing SWD-only service on Hojicha44. [MCUboot serial recovery](https://docs.mcuboot.com/serial_recovery.html) · [Swap and test boot](https://docs.mcuboot.com/design.html)
