# Compile only. This script never opens a serial port.
$ErrorActionPreference = 'Stop'
$esp = Join-Path $env:LOCALAPPDATA 'Arduino15\packages\esp32'
$rom = Join-Path $esp 'hardware\esp32\2.0.17\tools\sdk\esp32\ld\esp32.rom.ld'
$compiler = Join-Path $esp 'tools\xtensa-esp32-elf-gcc\esp-2021r2-patch5-8.4.0\bin\xtensa-esp32-elf-gcc.exe'
$tool = Join-Path $esp 'tools\esptool_py\4.5.1\esptool.exe'
$out = Join-Path $PSScriptRoot '..\..\..\build\oled-ram'
New-Item -ItemType Directory -Path $out -Force | Out-Null
& $compiler -Wall -Wextra -Werror -Os -mlongcalls -mtext-section-literals -fno-builtin -nostdlib -nostartfiles -static -fno-jump-tables -T "$PSScriptRoot\ram.ld" -T $rom "$PSScriptRoot\panel.c" -o "$out\panel.elf"
if ($LASTEXITCODE) {throw 'RAM panel build failed'}
& $tool --chip esp32 elf2image -o "$out\panel.bin" "$out\panel.elf"
if ($LASTEXITCODE) {throw 'RAM image conversion failed'}
& $tool --chip esp32 image_info "$out\panel.bin"
if ($LASTEXITCODE) {throw 'Image inspection failed'}
