#!/bin/bash
# Builds a test disk and an early system from a folder of this lab.
#   tools/build.sh starter            tools/build.sh solution
#   tools/build.sh starter 200        adds 200 MB of ballast to the early system
# Everything it makes is in work/. It needs no root and never opens /boot.
set -eu
cd "$(dirname "$0")/.."
[ -d "${1:-}/early" ] || { echo "Say which folder: tools/build.sh starter" >&2; exit 2; }
folder=$1 ballast=${2:-0} lab=$PWD work=$PWD/work
PATH=$PATH:/usr/sbin:/sbin
for tool in qemu-system-x86_64 qemu-img cryptsetup mke2fs cpio modprobe zstd apt-get dpkg-deb; do
    command -v $tool > /dev/null || { echo "$tool is missing. See setup/README.md, part 4." >&2; exit 1; }
done
mkdir -p "$work"

# Downloads a package and unpacks it into work/. Nothing is installed.
fetch() {
    [ -d "$work/$1" ] && return
    echo "Downloading $1 (nothing is installed)"
    rm -rf "$work/download"; mkdir "$work/download"
    (cd "$work/download" && apt-get download -q "$1" > log 2>&1) || { cat "$work/download/log" >&2; return 1; }
    dpkg-deb -x "$work/download/"*.deb "$work/download/tree"
    mv "$work/download/tree" "$work/$1"; rm -rf "$work/download"
}

# 1. A kernel. The one in /boot can be read only by root on Ubuntu, so a copy comes
#    from the package archive. Its drivers must have exactly the same version.
kernel=${KERNEL:-$(uname -r)} drivers=/
if ! modprobe -S "$kernel" --show-depends dm-crypt > /dev/null 2>&1; then
    kernel=$(apt-cache depends linux-image-virtual | sed -n 's/.*Depends: linux-image-//p' | head -n 1)
    [ -n "$kernel" ] || { echo "No kernel package was found." >&2; exit 1; }
    echo "The drivers of this computer's kernel aren't here. Using $kernel; the drivers are a download of about 170 MB."
    fetch "linux-modules-$kernel"
    drivers=$work/linux-modules-$kernel
    # Newer packages keep the drivers in usr/lib, but the tools look in lib.
    [ -e "$drivers/lib" ] || ln -s usr/lib "$drivers/lib"
    [ -e "$drivers/lib/modules/$kernel/modules.dep" ] || depmod -b "$drivers" "$kernel"
fi
fetch "linux-image-$kernel"
ln -sf "$(cd "$work" && ls "linux-image-$kernel"/boot/vmlinuz-*)" "$work/kernel"
fetch busybox-static
busybox=$(find "$work/busybox-static" -name busybox -type f)

# 2. The early system: a folder that becomes one compressed archive.
tree=$work/early-$folder
rm -rf "$tree"; mkdir -p "$tree"/{bin,sbin,etc,proc,sys,dev,modules}
cp "$busybox" "$tree/bin/busybox"
for name in $("$busybox" --list | grep -vx busybox); do ln -s busybox "$tree/bin/$name"; done
copy() { mkdir -p "$tree$(dirname "$1")"; cp -L "$1" "$tree$1"; }
cp -L "$(command -v cryptsetup)" "$tree/sbin/cryptsetup"
for library in $(ldd "$(command -v cryptsetup)" | grep -o '/[^ ]*'); do copy "$library"; done
modprobe -d "$drivers" -S "$kernel" --show-depends dm-crypt | sed -n 's/^insmod \([^ ]*\).*/\1/p' | while read -r file; do
    name=$(basename "$file" | sed 's/\.ko.*/.ko/')
    case $file in
        *.zst) zstd -dqc "$file" ;; *.xz) xz -dc "$file" ;; *.gz) gzip -dc "$file" ;; *) cat "$file" ;;
    esac > "$tree/modules/$name"
    echo "$name" >> "$tree/modules/order"
done
touch "$tree/modules/order"
cp tools/early-init "$tree/init"; chmod 755 "$tree/init"
cp -r "$folder/early/." "$tree/"
chmod -R a+rx "$tree/start.d" "$tree/stop.d" "$tree/heartbeat"
[ "$ballast" = 0 ] || head -c "${ballast}M" /dev/urandom > "$tree/ballast"

# 3. The list of encrypted disks. Ubuntu's own tool keeps a line if THIS computer needs
#    the disk for its own system, or if the line is marked "initramfs". This lab never
#    looks at your disks, so here only the mark counts. Lines without it are left out.
awk '$4 ~ /(^|,)initramfs(,|$)/' "$folder/crypttab" > "$tree/etc/crypttab"

(cd "$tree" && find . | cpio -o -H newc -R 0:0 --quiet) | gzip -1 > "$work/initrd-$folder"

# 4. The encrypted disk: an ext4 file system made from a folder, then encrypted. Both
#    tools write into plain files, so no root is needed. The passphrase is "test".
disk=$work/disk-$folder
rm -rf "$disk"*; mkdir -p "$disk.tree"/{bin,sbin,etc,proc,sys,dev}
cp "$busybox" "$disk.tree/bin/busybox"
for name in $("$busybox" --list | grep -vx busybox); do ln -s busybox "$disk.tree/bin/$name"; done
cp tools/real-init "$disk.tree/sbin/init"; chmod 755 "$disk.tree/sbin/init"
cp -r "$folder/disk/." "$disk.tree/"
truncate -s 16M "$disk.plain"
mke2fs -q -t ext4 -E root_owner=0:0 -d "$disk.tree" "$disk.plain"
qemu-img convert -O luks --object secret,id=key,data=test -o key-secret=key,iter-time=10 -f raw "$disk.plain" "$disk"
rm -rf "$disk.plain" "$disk.tree"
echo "Built work/initrd-$folder ($(($(stat -Lc %s "$work/initrd-$folder") / 1000000)) MB) and work/disk-$folder"
