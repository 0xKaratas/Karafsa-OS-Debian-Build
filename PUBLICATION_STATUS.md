# Publication status

This repository is the Debian Bookworm live-build configuration from the supplied archive. It is kept separate from the legacy Kali live-build tree because the two archives use different build layouts and package bases; they were not merged without an end-to-end build.

Before calling this stable, validate package lists against the current Debian/Kali repositories, review all build hooks and privilege assumptions, run the full ISO build, boot-test in QEMU/VirtualBox, and test installation/login/network/Tor behavior. Those integration tests were not run here.
