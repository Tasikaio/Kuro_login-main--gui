# 库街区登录

本项目为 [Kuro-AutoSignin](https://github.com/mxyooR/Kuro-autosignin) 的附属项目，用来获取库街区登录 Token 的功能。

## GUI 一键登录与自动同步

运行 `python kuro_login_gui.py`（或打包后的 EXE），输入手机号和短信验证码登录成功后：

- **自动同步目录不是写死的**：只读取环境变量 `KURO_TOKEN_DIR`。配置了就自动把 `<userId>.json` 写到该目录（不存在会自动创建）；没配置就不自动写任何文件，登录照常成功，并提示使用兜底按钮。
- **保存到当前目录**：兜底按钮，把 `<userId>.json` 写到程序所在目录（打包后是 EXE 所在目录，不受快捷方式工作目录影响）。
- **另存为…**：弹出文件对话框手动选择保存位置。
- **复制Token**：保持原样。

例如在本机配置自动同步目录（打开新的终端/重新启动 EXE 后生效）：

```powershell
setx KURO_TOKEN_DIR "C:\Users\Tasikaio\Nutstore\1\config\kuro-tokens"
```

坚果云客户端会自动同步落盘的文件，云函数签到前通过 WebDAV 读取。导出文件里的 `deviceCode` 与实际发短信、`sdkLogin` 使用的设备号一致；写入采用临时文件 + 原子替换，失败不会破坏已有文件。

修改代码后推送到 `main` 或提交 PR，GitHub Actions 会运行单元测试并用 Nuitka 编译 Windows 可执行文件，上传为 `KuroBBSToken-windows-x64` 构建产物；推送 `v*` 标签时会由单独的发布任务创建 Release（附 SHA-256 校验文件）。workflow 会在运行时读取 runner 的逻辑 CPU 数，`--jobs` 使用全部可用 CPU，不写死线程数；同时关闭了耗时的 LTO，构建日志会实时输出 SCons 进度。

## 验证码类型说明

库街区目前使用两种验证码类型：
1. **图标点选验证码**：需要识别并点击图片中的特定图标
2. **滑块验证码**：需要拖动滑块到指定位置


## 环境配置

### 方式一：使用conda虚拟环境（推荐）

```bash
# 创建虚拟环境
conda create -n kuro_login python=3.11 -y

# 激活环境
conda activate kuro_login

#图标点选
pip install -r requirements.txt

#图标点选
pip install -r requirements_slice.txt
```

### 方式二：直接安装

```bash
#图标点选
pip install -r requirements.txt

#滑块验证码
pip install -r requirements_slice.txt
```

## Token获取方法

在使用脚本前，需要获取你的登录 Token。以下提供四种方法：

### 方法一：使用 `sms_send.py` 获取 Token（图标点选验证码）
> **来源**: [@Ko-Koa](https://github.com/Ko-Koa)

1. 确保已安装完整版依赖：`pip install -r requirements.txt`
2. 运行 `sms_send.py`
3. 输入你的手机号，获取验证码
4. 输入验证码，脚本会返回你的 `token` 和其他相关信息,并写入当前目录下的`login_data.json`文件中

**图标点选的图片处理部分代码来自** [Bump-mann/simple_ocr: 一个简单的识别验证码的代码](https://github.com/Bump-mann/simple_ocr)

> [!WARNING]
>
> 1.由于目前库街区已换回滑块验证,关于图标点选验证仅使用极验官网的Demo进行测试,并不能保证使用
>
> 且识别点选的模型是用网络上的模型,并不保证识别率
>
> 2.由于`ddddocr`模块目前并不支持3.13以上版本,安装环境时注意`python`版本控制在`3.13`以下

### 方法二：使用 `login.py` 获取 Token（手动获取验证码）
> **来源**: [@2314933036](https://github.com/2314933036)

**注意**：可能会失效

1. 打开 [库街区登录页面](https://www.kurobbs.com/mc/home/)
2. 获取你的登录验证码，但**不要点击登录**
3. 安装基础依赖：`pip install uuid requests`
4. 运行 `login.py`，输入手机号和验证码
5. 脚本会返回你的 `token` 和其他相关信息

### 方法四：自行抓包

1. **iOS 用户**：可以下载抓包软件（如 Stream、Reqable 等）进行抓包
2. **Android 用户**：请自行研究抓包方法
3. **抓包目标**：获取登录请求中的 `token` 和其他相关信息
