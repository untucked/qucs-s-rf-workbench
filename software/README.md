# Local third-party software

- Download `Qucs-S-26.2.0-win64.zip` from the [official release](https://github.com/ra3xdh/qucs_s/releases/tag/26.2.0) and verify SHA-256 `f86044be4a99b0f3d216cd6df91fdb4943ce3adcc67127275cda60cffaa16479`. Extract into `software` so that `software/bin/qucs-s.exe` and `software/share/qucs-s` exist.
- From the workspace root, obtain the examples and source using `git clone --depth 1 --branch 26.2.0 https://github.com/ra3xdh/qucs_s.git software/qucs-s-source`.
- The optional Xyce setup uses the Windows serial NORAD package from [Sandia](https://xyce.sandia.gov/downloads/executables/). The installer archive was extracted using 7-Zip into `software/xyce-7.10`, retaining `bin` and `share`. Check `software/xyce-7.10/bin/Xyce.exe -v` and set that absolute path in the GUI.
