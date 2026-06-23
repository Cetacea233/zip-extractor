# 压缩包文件提取工具

从压缩包中批量提取文件名包含指定关键字的文件。

## 功能特点

- 支持多种压缩格式：[ZIP](https://zh.wikipedia.org/wiki/ZIP_(%E6%96%87%E4%BB%B6%E6%A0%BC%E5%BC%8F))、[RAR](https://zh.wikipedia.org/wiki/RAR)、[7z](https://zh.wikipedia.org/wiki/7z)、[TAR](https://zh.wikipedia.org/wiki/Tar_(%E8%AE%A1%E7%AE%97%E6%9C%BA))、[GZ](https://zh.wikipedia.org/wiki/Gzip) 等
- 自动检测并处理嵌套压缩包
- 自定义匹配关键字
- 智能文件命名，避免重名冲突
- 单文件 exe，无需安装任何依赖
- 交互式操作，提取前预览匹配文件

## 下载使用

前往 [Releases](../../releases) 页面下载最新版本的 `图片提取工具.exe`。

## 使用方法

### 交互式运行（推荐）

双击运行 `图片提取工具.exe`，按提示操作：

1. 输入压缩包所在目录路径
2. 输入要匹配的关键字
3. 查看匹配的文件列表
4. 按回车确认提取
5. 提取完成后自动打开输出文件夹

### 命令行运行

```bash
# 指定关键字和输入目录
图片提取工具.exe -k 监督表 -i D:\压缩包目录

# 指定输出目录
图片提取工具.exe -k 监督表 -i D:\压缩包目录 -o D:\输出目录
```

### 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `-k, --keyword` | 要匹配的关键字 | 交互式输入 |
| `-o, --output` | 输出目录 | 输入目录下的"提取结果"文件夹 |
| `-i, --input` | 输入目录 | 交互式输入 |

## 输出文件命名规则

提取的文件按以下格式命名：

```
压缩包名_文件名.扩展名
```

例如：
- 压缩包 `宿舍.zip` 中的 `监督表.jpg` → `宿舍_监督表.jpg`
- 如有重名，自动添加序号：`宿舍_监督表_2.jpg`

## 支持的压缩格式

[ZIP](https://zh.wikipedia.org/wiki/ZIP_(%E6%96%87%E4%BB%B6%E6%A0%BC%E5%BC%8F))、[RAR](https://zh.wikipedia.org/wiki/RAR)、[7z](https://zh.wikipedia.org/wiki/7z)、[TAR](https://zh.wikipedia.org/wiki/Tar_(%E8%AE%A1%E7%AE%97%E6%9C%BA))、[GZ](https://zh.wikipedia.org/wiki/Gzip)、[BZIP2](https://zh.wikipedia.org/wiki/Bzip2)、[XZ](https://zh.wikipedia.org/wiki/XZ_Utils) 等常见格式

## 支持的文件格式

所有文件格式均可匹配，不限于图片。

## 许可证

[MIT License](https://zh.wikipedia.org/wiki/MIT%E8%AE%B8%E5%8F%AF%E8%AF%81)
