# Решения P0
Цель UE 5.7.x из Epic Launcher, VS 2022 17.14, v143, SDK 26100. Закрепить патч после проверки Build.version. [Матрица Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/setting-up-visual-studio-development-environment-for-cplusplus-projects-in-unreal-engine).
Blender 4.5.6 LTS a78963ed6435, встроенный bpy, архив проверен по SHA-256 Blender. Python Codex 3.12.16 отдельно. Git 2.56.0.windows.4, LFS 3.8.1 локально. Публичный origin https://github.com/h1r0i0/h1r0-fracture. Перед отправкой тяжёлых файлов проверить квоты LFS.
Тяжёлые операции выполнять последовательно при 16 ГиБ RAM. DLSS проверять отдельно после подтверждения совместимости плагина.
Только для автономной проверки C++ без SDK — локальный Clang 17.0.3 из npm @oven/zig-win32-x64 0.12.0-dev.1286, SHA-512 пакета сверен с реестром. В сборку UE не включать.
