# Compile only. This script never opens a serial port.
$ErrorActionPreference = 'Stop'
$esp = Join-Path $env:LOCALAPPDATA 'Arduino15\packages\esp32'
$rom = Join-Path $esp 'hardware\esp32\2.0.17\tools\sdk\esp32\ld\esp32.rom.ld'
$compiler = Join-Path $esp 'tools\xtensa-esp32-elf-gcc\esp-2021r2-patch5-8.4.0\bin\xtensa-esp32-elf-gcc.exe'
$tool = Join-Path $esp 'tools\esptool_py\4.5.1\esptool.exe'
$out = Join-Path $PSScriptRoot '..\..\..\build\enable-ram'
New-Item -ItemType Directory -Path $out -Force | Out-Null
& $compiler -Wall -Wextra -Werror -Os -mlongcalls -mtext-section-literals -fno-builtin -nostdlib -nostartfiles -static -fno-jump-tables -T "$PSScriptRoot\ram.ld" -T $rom "$PSScriptRoot\check.c" -o "$out\check.elf"
if ($LASTEXITCODE) {throw 'RAM check build failed'}
& $tool --chip esp32 elf2image -o "$out\check.bin" "$out\check.elf"
if ($LASTEXITCODE) {throw 'RAM image conversion failed'}
& $tool --chip esp32 image_info "$out\check.bin"
if ($LASTEXITCODE) {throw 'Image inspection failed'}
