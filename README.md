# 肉肉（Rou Pet）

像素风棕色贵宾犬桌面宠物，基于 Electron 开发。项目已经配置好 **GitHub Actions 自动打包**：

- macOS：自动产出 `.dmg` 和 `.zip`
- Windows：自动产出 `.exe` 安装包（NSIS）和便携版 `portable.exe`

---

## 1. 本地开发运行

### 安装依赖

```bash
npm install
```

### 启动桌面宠物

```bash
npm start
```

---

## 2. 本地手动打包

### 打包所有当前平台支持的安装包

```bash
npm run dist
```

### 仅生成解包目录（调试用）

```bash
npm run pack
```

> 说明：
> - 在 macOS 本机执行，主要会打出 macOS 包。
> - Windows 安装包建议通过 GitHub Actions 在 Windows runner 上自动构建。

---

## 3. GitHub Actions 自动出包

仓库内已经包含工作流：

```text
.github/workflows/build-release.yml
```

它支持两种触发方式：

### 方式 A：手动触发
进入 GitHub 仓库页面：

1. 打开 **Actions**
2. 选择 **Build Desktop Pet**
3. 点击 **Run workflow**

运行完成后，你可以在本次 Actions 的 **Artifacts** 中下载：

- `macos-build`
- `windows-build`

### 方式 B：发版本标签自动发布
当你推送形如 `v1.0.0` 的 tag 后：

```bash
git tag v1.0.0
git push origin v1.0.0
```

GitHub Actions 会自动：

- 构建 macOS 安装包
- 构建 Windows 安装包
- 把产物上传到该 tag 对应的 **GitHub Release**

---

## 4. 普通用户怎么下载安装

建议直接让用户去 GitHub 仓库右侧的 **Releases** 页面下载。

### macOS 用户
下载以下任一文件：

- `肉肉桌面宠物-1.0.0.dmg`
- `肉肉桌面宠物-1.0.0-mac.zip`

安装方法：

1. 双击打开 `.dmg`
2. 把「肉肉桌面宠物」拖进「应用程序」
3. 从「应用程序」中打开

如果第一次提示“无法验证开发者”，可这样处理：

1. 右键 App
2. 点击“打开”
3. 再确认一次“打开”

### Windows 用户
推荐下载：

- `肉肉桌面宠物 Setup 1.0.0.exe`

安装方法：

1. 双击 `Setup.exe`
2. 按提示下一步安装
3. 安装完成后从桌面或开始菜单启动

如果不想安装，也可以下载：

- `肉肉桌面宠物 Portable 1.0.0.exe`

这个版本通常可直接双击运行，但首次启动可能会稍慢。

---

## 5. 项目结构

```text
rou-pet/
├── .github/workflows/build-release.yml   # GitHub Actions 自动构建
├── assets/                               # 图标等资源
├── run/                                  # 精灵图、元数据与运行资源
├── main.js                               # Electron 主进程
├── preload.js                            # Electron 预加载脚本
├── pet-window.html                       # 桌面宠物窗口页面
├── preview.html                          # 预览页面
└── package.json                          # 构建与打包配置
```

---

## 6. 当前打包配置说明

已经在 `package.json` 中配置：

- `electron-builder`
- macOS 构建目标：`dmg`、`zip`
- Windows 构建目标：`nsis`、`portable`

也就是说，你后续只需要：

1. 把代码推到 GitHub
2. 运行 Actions 或打 tag
3. 去 Artifacts / Releases 下载成品

---

## 7. 建议发布方式

如果你想发给朋友直接下载，最推荐这样做：

1. 推送到 GitHub
2. 打一个版本 tag，例如 `v1.0.0`
3. 等 Actions 跑完
4. 把 Release 页面链接发给对方

这样对方不用装 Node.js，也不用自己构建，直接下载对应系统的安装包即可。
