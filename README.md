# Video2Pictures

离线桌面工具，按帧将视频或单帧、多帧 DICOM 导出为 PNG 或 JPEG。

## Code signing policy

**Windows 签名状态**：v1.2.0 的主程序和安装程序均未签名。项目正在准备申请 [SignPath Foundation 免费开源代码签名](https://signpath.org/terms)。获批并验证签名后，将在相应版本的下载页注明签名服务和证书发布者。

**维护与审批**：[SuzukiRenn](https://github.com/SuzukiRenn) 维护仓库及发布流程。拟由该账号负责代码审查和发布签名审批。启用签名后，外部贡献须经维护者审查，参与成员须在 GitHub 和 SignPath 使用多因素认证，每次签名须由审批人核对发布标签、提交及对应的 GitHub Actions 构建产物后手动批准。申请签名的目标是本项目构建的 Windows 主程序和安装程序。随包第三方库保留各自的来源和签名。

### Privacy policy

视频、DICOM 和导出的图片均在用户选择的位置处理。应用不会将影像、DICOM 元数据、文件名或使用记录发送给维护者或分析服务。Windows 安装程序在本机创建程序文件、开始菜单入口和卸载项。

## 下载与使用

从 [GitHub Releases](https://github.com/SuzukiRenn/Video2Pictures/releases) 下载对应系统的安装包或便携 ZIP。

| 系统 | 安装包 | 便携版 |
| --- | --- | --- |
| Windows x64 | `Video2Pictures-windows-x64-setup.exe` | `Video2Pictures-windows-x64.zip` |
| macOS Apple Silicon | `Video2Pictures-macos-arm64.pkg` | `Video2Pictures-macos-arm64.zip` |
| macOS Intel | `Video2Pictures-macos-x64.pkg` | `Video2Pictures-macos-x64.zip` |

Windows 安装包默认安装到当前用户的 `%LOCALAPPDATA%\Programs\Video2Pictures`，从开始菜单启动，也可通过系统的已安装应用列表卸载。Windows 便携版解压后打开 `Video2Pictures.exe`，将 `_internal` 留在同一目录。

macOS 安装包将应用放入 `/Applications`，便携版解压后打开 `Video2Pictures.app`。应用使用临时签名，PKG 尚未做 Apple 公证，首次打开时系统可能拦截。

安装包随附许可文本和[第三方组件来源说明](third-party/README.md)。

选择源文件后等待帧数出现。默认输出到源文件旁的 `<文件名>_frames`，也可选其他目录。帧号从 1 开始。

- **全部帧**导出所有帧。
- **均匀抽取**覆盖首尾帧，只抽 1 张时取首帧。
- **指定帧号 / 范围**接受 `1,3-5` 这样的输入，按原始帧号升序导出，每个帧号只导出一次。
- **每 N 帧取 1 张**从第 1 帧开始，每次前进 N 帧。N 填正整数，例如源文件有 9 帧，填 `3` 会导出第 1、4、7 帧。填 `1` 导出全部，N 大于总帧数时只导出首帧。

默认 PNG，JPEG 为有损压缩。输出按原始帧号命名，如 `frame_000005.png`。文件名冲突时追加 `_2` 等后缀。取消或出错后，已经写完的图片会保留。

视频按播放顺序计数，长视频需要先解码一遍。导出保留像素分辨率，并应用视频的直角旋转元数据。DICOM 读取文件内的帧，灰阶输出为 8 位显示图，优先使用 VOI LUT 或第一组窗宽窗位，处理 MONOCHROME1 反相。支持常见未压缩灰阶、RGB 和 YBR 图像，以及解码器可读的压缩格式。遇到无法解码的文件时，窗口会显示原因。请保留原始 DICOM 以保留原始像素值及元数据。

## 许可

本项目自有代码采用 MIT 许可证。随包提供的第三方组件各自适用其上游许可。 [MIT 许可证](LICENSE) · [第三方许可与组件来源](third-party/README.md)

## 从源码运行和打包

使用带 Tk 的 Python 3.14。在项目目录执行以下命令。Windows 可用 `py -3.14` 创建环境，之后用 `.venv\Scripts\python.exe`。macOS 用 `.venv/bin/python`。

```sh
python3.14 -m venv .venv
```

以下命令中的 `python` 指该环境中的 Python。

```sh
python -m pip install --only-binary=:all: -r requirements.txt
python -m video2pictures
python -m unittest discover -v
```

在目标系统与架构上使用 CI 锁定的 Python 3.14.6 安装打包依赖，再构建并验证 ZIP。

```sh
python -m pip install --only-binary=:all: -r requirements-build.txt
python scripts/package.py
python -m tests.smoke release/Video2Pictures-windows-x64.zip
```

最后一条命令按平台更换 ZIP 文件名。加上 `--installer-version 1.2.0` 可同时生成 ZIP 和安装包。Windows 构建需 Inno Setup 6.3 或 7，编译器位于其他目录时用 `--iscc` 指定，检测到简体中文语言文件时优先使用它。macOS 构建使用系统的 `pkgbuild` 和 `productbuild`。

本机可以使用独立输出目录构建，保留日常使用的便携版。

```sh
python scripts/package.py --installer-version 1.2.0 --work-dir build/v1.2.0 --dist-dir dist/v1.2.0 --release-dir release/v1.2.0
```

GitHub Actions 在三种目标系统上构建两个版本，并用合成视频和 DICOM 分别验证解压后的应用和实际安装的应用。Windows 还验证开始菜单入口和卸载。`main` 的构建结果在 Actions 中下载，`v*` 标签通过全部检查后生成六个 Release 附件。
