"""
压缩包文件提取工具
功能：从压缩包中提取文件名包含指定关键字的文件
支持格式：zip、rar、7z、tar、gz 等常见格式
"""

import os
import sys
import subprocess
import shutil
import tempfile
import zipfile
import tarfile
from pathlib import Path
from typing import List, Set
import argparse


def get_seven_zip_path() -> str:
    """获取 7z.exe 的路径（支持打包后的单文件模式）"""
    if getattr(sys, 'frozen', False):
        base_path = Path(sys._MEIPASS) / 'Lib'
    else:
        base_path = Path(__file__).parent / 'Lib'

    seven_zip = base_path / '7z.exe'
    if seven_zip.exists():
        return str(seven_zip)

    raise FileNotFoundError(f"找不到 7z.exe (查找路径: {seven_zip})")


def get_archive_stem(archive_path: Path) -> str:
    """获取压缩包的基本名称（去掉所有压缩后缀）"""
    name = archive_path.name
    for ext in ['.tar.gz', '.tar.bz2', '.tar.xz']:
        if name.lower().endswith(ext):
            return name[:-len(ext)]
    return archive_path.stem


def generate_output_filename(archive_stem: str, file_name: str, existing_files: Set[str]) -> str:
    """
    生成输出文件名
    格式：压缩包名_文件名.扩展名
    重复时添加序号：压缩包名_文件名_2.扩展名
    """
    stem = Path(file_name).stem
    suffix = Path(file_name).suffix
    base_name = f"{archive_stem}_{stem}"

    candidate = f"{base_name}{suffix}"
    if candidate not in existing_files:
        return candidate

    counter = 2
    while True:
        candidate = f"{base_name}_{counter}{suffix}"
        if candidate not in existing_files:
            return candidate
        counter += 1


def is_archive(filename: str) -> bool:
    """判断文件是否为压缩包"""
    archive_exts = {'.zip', '.rar', '.7z', '.tar', '.gz', '.tgz', '.bz2', '.xz'}
    return Path(filename).suffix.lower() in archive_exts


def scan_archive_files(input_dir: Path) -> List[Path]:
    """扫描目录中的压缩包文件"""
    archive_extensions = {'.zip', '.rar', '.7z', '.tar', '.gz', '.tgz', '.bz2', '.xz'}
    return sorted([
        f for f in input_dir.iterdir()
        if f.is_file() and f.suffix.lower() in archive_extensions
    ])


def decode_zip_filename(filename: str) -> str:
    """
    解码ZIP文件名（处理中文编码问题）
    ZIP文件内部使用cp437编码存储文件名，中文字符需要转换为gbk
    """
    try:
        return filename.encode('cp437').decode('gbk')
    except:
        try:
            return filename.encode('cp437').decode('utf-8')
        except:
            return filename


def find_files_in_zip(archive_path: Path, keyword: str) -> List[str]:
    """在 ZIP 压缩包中查找匹配的文件"""
    matched = []
    try:
        with zipfile.ZipFile(archive_path, 'r') as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue

                decoded_name = decode_zip_filename(info.filename)
                basename = Path(decoded_name).name
                if keyword in decoded_name or keyword in basename:
                    matched.append(decoded_name)
    except:
        pass
    return matched


def run_seven_zip(seven_zip: str, args: list) -> str:
    """运行7z命令并返回输出（二进制模式避免编码问题）"""
    try:
        result = subprocess.run(
            [seven_zip] + args,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        # 尝试多种编码解码
        for encoding in ['utf-8', 'gbk', 'cp936', 'latin1']:
            try:
                output = result.stdout.decode(encoding)
                # 清理行尾的 \r\n
                output = output.replace('\r\n', '\n').replace('\r', '\n')
                return output
            except:
                continue
        output = result.stdout.decode('latin1')
        output = output.replace('\r\n', '\n').replace('\r', '\n')
        return output
    except Exception as e:
        return ""


def find_files_in_archive(archive_path: Path, keyword: str, seven_zip: str) -> List[str]:
    """在压缩包中查找匹配的文件"""
    matched = []
    name = archive_path.name.lower()

    if name.endswith('.zip'):
        return find_files_in_zip(archive_path, keyword)

    try:
        output = run_seven_zip(seven_zip, ['l', '-ba', '-sccUTF-8', str(archive_path)])

        for line in output.strip().split('\n'):
            if line.strip():
                parts = line.split(None, 5)
                if len(parts) >= 6:
                    file_path = parts[5]
                    filename = Path(file_path).name
                    if keyword in file_path or keyword in filename:
                        matched.append(file_path)
    except:
        pass

    return matched


def process_zip(
    archive_path: Path,
    keyword: str,
    output_dir: Path,
    existing_files: Set[str],
    root_stem: str
) -> List[str]:
    """处理 ZIP 压缩包"""
    extracted = []

    try:
        with zipfile.ZipFile(archive_path, 'r') as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue

                decoded_name = decode_zip_filename(info.filename)
                basename = Path(decoded_name).name

                # 检查是否为嵌套压缩包
                if is_archive(basename):
                    with tempfile.TemporaryDirectory() as temp_dir:
                        zf.extract(info, temp_dir)
                        nested_path = Path(temp_dir) / info.filename
                        if nested_path.exists():
                            nested = process_archive(
                                nested_path, keyword, output_dir, existing_files, root_stem
                            )
                            extracted.extend(nested)
                    continue

                # 检查文件名是否包含关键字
                if keyword in decoded_name or keyword in basename:
                    output_name = generate_output_filename(root_stem, decoded_name, existing_files)

                    with zf.open(info) as src, open(output_dir / output_name, 'wb') as dst:
                        shutil.copyfileobj(src, dst)

                    existing_files.add(output_name)
                    extracted.append(output_name)
                    print(f"  [OK] 提取: {output_name}")

    except zipfile.BadZipFile:
        print(f"  [ERROR] 无效的 ZIP 文件: {archive_path.name}")
    except Exception as e:
        print(f"  [ERROR] 处理 ZIP 时出错: {e}")

    return extracted


def process_rar(
    archive_path: Path,
    keyword: str,
    output_dir: Path,
    existing_files: Set[str],
    root_stem: str,
    seven_zip: str
) -> List[str]:
    """处理 RAR 压缩包"""
    extracted = []

    try:
        output = run_seven_zip(seven_zip, ['l', '-ba', '-sccUTF-8', str(archive_path)])

        files = []
        for line in output.strip().split('\n'):
            if line.strip():
                parts = line.split(None, 5)
                if len(parts) >= 6:
                    files.append(parts[5])

        for file_path in files:
            filename = Path(file_path).name

            # 检查是否为嵌套压缩包
            if is_archive(filename):
                with tempfile.TemporaryDirectory() as temp_dir:
                    run_seven_zip(seven_zip, ['x', '-sccUTF-8', str(archive_path), f'-o{temp_dir}', file_path, '-y'])
                    nested_path = Path(temp_dir) / file_path
                    if nested_path.exists():
                        nested = process_archive(
                            nested_path, keyword, output_dir, existing_files, root_stem
                        )
                        extracted.extend(nested)
                continue

            # 检查文件名是否包含关键字
            if keyword in filename or keyword in file_path:
                output_name = generate_output_filename(root_stem, filename, existing_files)

                with tempfile.TemporaryDirectory() as temp_dir:
                    run_seven_zip(seven_zip, ['x', '-sccUTF-8', str(archive_path), f'-o{temp_dir}', file_path, '-y'])
                    extracted_path = Path(temp_dir) / file_path
                    if extracted_path.exists():
                        shutil.copy2(str(extracted_path), str(output_dir / output_name))

                existing_files.add(output_name)
                extracted.append(output_name)
                print(f"  [OK] 提取: {output_name}")

    except Exception as e:
        print(f"  [ERROR] 处理 RAR 时出错: {e}")

    return extracted


def process_7z(
    archive_path: Path,
    keyword: str,
    output_dir: Path,
    existing_files: Set[str],
    root_stem: str,
    seven_zip: str
) -> List[str]:
    """处理 7z 压缩包"""
    extracted = []

    try:
        output = run_seven_zip(seven_zip, ['l', '-ba', '-sccUTF-8', str(archive_path)])

        files = []
        for line in output.strip().split('\n'):
            if line.strip():
                parts = line.split(None, 5)
                if len(parts) >= 6:
                    files.append(parts[5])

        for file_path in files:
            filename = Path(file_path).name

            # 检查是否为嵌套压缩包
            if is_archive(filename):
                with tempfile.TemporaryDirectory() as temp_dir:
                    run_seven_zip(seven_zip, ['x', '-sccUTF-8', str(archive_path), f'-o{temp_dir}', file_path, '-y'])
                    nested_path = Path(temp_dir) / file_path
                    if nested_path.exists():
                        nested = process_archive(
                            nested_path, keyword, output_dir, existing_files, root_stem
                        )
                        extracted.extend(nested)
                continue

            # 检查文件名是否包含关键字
            if keyword in filename or keyword in file_path:
                output_name = generate_output_filename(root_stem, filename, existing_files)

                with tempfile.TemporaryDirectory() as temp_dir:
                    run_seven_zip(seven_zip, ['x', '-sccUTF-8', str(archive_path), f'-o{temp_dir}', file_path, '-y'])
                    extracted_path = Path(temp_dir) / file_path
                    if extracted_path.exists():
                        shutil.copy2(str(extracted_path), str(output_dir / output_name))

                existing_files.add(output_name)
                extracted.append(output_name)
                print(f"  [OK] 提取: {output_name}")

    except Exception as e:
        print(f"  [ERROR] 处理 7z 时出错: {e}")

    return extracted


def process_tar(
    archive_path: Path,
    keyword: str,
    output_dir: Path,
    existing_files: Set[str],
    root_stem: str
) -> List[str]:
    """处理 TAR/GZ/BZ2/XZ 压缩包"""
    extracted = []

    try:
        with tarfile.open(archive_path, 'r:*') as tf:
            for info in tf.getmembers():
                if not info.isfile():
                    continue

                filename = Path(info.name).name

                # 检查是否为嵌套压缩包
                if is_archive(filename):
                    with tempfile.TemporaryDirectory() as temp_dir:
                        tf.extract(info, temp_dir)
                        extracted_path = Path(temp_dir) / info.name

                        nested = process_archive(
                            extracted_path, keyword, output_dir, existing_files, root_stem
                        )
                        extracted.extend(nested)
                    continue

                # 检查文件名是否包含关键字
                if keyword in filename or keyword in info.name:
                    output_name = generate_output_filename(root_stem, filename, existing_files)

                    tf.extract(info, output_dir)
                    extracted_path = output_dir / info.name
                    final_path = output_dir / output_name
                    if extracted_path.exists() and extracted_path != final_path:
                        extracted_path.rename(final_path)

                    existing_files.add(output_name)
                    extracted.append(output_name)
                    print(f"  [OK] 提取: {output_name}")

    except tarfile.TarError:
        print(f"  [ERROR] 无效的 TAR 文件: {archive_path.name}")
    except Exception as e:
        print(f"  [ERROR] 处理 TAR 时出错: {e}")

    return extracted


def process_archive(
    archive_path: Path,
    keyword: str,
    output_dir: Path,
    existing_files: Set[str],
    root_stem: str = None
) -> List[str]:
    """处理压缩包，自动识别格式"""
    if root_stem is None:
        root_stem = get_archive_stem(archive_path)

    try:
        seven_zip = get_seven_zip_path()
    except FileNotFoundError:
        seven_zip = None

    name = archive_path.name.lower()

    if name.endswith('.zip'):
        return process_zip(archive_path, keyword, output_dir, existing_files, root_stem)
    elif name.endswith('.rar'):
        if not seven_zip:
            print(f"  [ERROR] 处理 RAR 需要 7z.exe")
            return []
        return process_rar(archive_path, keyword, output_dir, existing_files, root_stem, seven_zip)
    elif name.endswith('.7z'):
        if not seven_zip:
            print(f"  [ERROR] 处理 7z 需要 7z.exe")
            return []
        return process_7z(archive_path, keyword, output_dir, existing_files, root_stem, seven_zip)
    elif any(name.endswith(ext) for ext in ['.tar', '.tar.gz', '.tgz', '.tar.bz2', '.tbz2', '.tar.xz', '.txz']):
        return process_tar(archive_path, keyword, output_dir, existing_files, root_stem)
    else:
        print(f"  [ERROR] 不支持的格式: {archive_path.name}")
        return []


def pause():
    """暂停等待用户按键"""
    os.system("pause")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='从压缩包中提取文件名包含指定关键字的文件')
    parser.add_argument('-k', '--keyword', help='要匹配的关键字')
    parser.add_argument('-o', '--output', help='输出目录')
    parser.add_argument('-i', '--input', help='输入目录')
    args = parser.parse_args()

    print(f"\n{'='*50}")
    print(f"压缩包文件提取工具")
    print(f"{'='*50}")

    # 获取 7z 路径
    try:
        seven_zip = get_seven_zip_path()
    except FileNotFoundError as e:
        print(f"错误: {e}")
        pause()
        sys.exit(1)

    # 获取输入目录
    if args.input:
        input_dir = Path(args.input).resolve()
        if not input_dir.exists() or not input_dir.is_dir():
            print(f"错误: 目录不存在或不是有效目录")
            pause()
            sys.exit(1)
    else:
        while True:
            input_path = input("\n请输入压缩包所在目录路径: ").strip().strip('"')
            input_dir = Path(input_path).resolve()
            if input_dir.exists() and input_dir.is_dir():
                break
            print(f"错误: 目录不存在或不是有效目录，请重新输入")

    # 扫描压缩包
    archive_files = scan_archive_files(input_dir)

    if not archive_files:
        print("\n未找到压缩包文件")
        pause()
        sys.exit(0)

    print(f"\n{'='*50}")
    print(f"检测到 {len(archive_files)} 个压缩包:")
    print(f"{'='*50}")
    for i, f in enumerate(archive_files, 1):
        print(f"  {i}. {f}")

    # 获取关键字
    if args.keyword:
        keyword = args.keyword
    else:
        keyword = input(f"\n请输入要匹配的关键字: ").strip()
        if not keyword:
            print("错误：关键字不能为空")
            pause()
            sys.exit(1)

    # 在所有压缩包中查找匹配的文件
    print(f"\n{'='*50}")
    print(f"正在搜索包含 \"{keyword}\" 的文件...")
    print(f"{'='*50}")

    all_matched = []
    for archive_path in archive_files:
        matched = find_files_in_archive(archive_path, keyword, seven_zip)
        if matched:
            print(f"\n{archive_path.name}:")
            for m in matched:
                print(f"  - {m}")
            all_matched.extend([(archive_path, m) for m in matched])

    if not all_matched:
        print(f"\n未找到包含 \"{keyword}\" 的文件")
        pause()
        sys.exit(0)

    print(f"\n{'='*50}")
    print(f"共找到 {len(all_matched)} 个匹配文件")
    print(f"{'='*50}")

    # 确认提取（命令行模式直接提取）
    if not args.keyword:
        confirm = input(f"\n是否开始提取？(按回车确认，输入 n 取消): ").strip().lower()
        if confirm == 'n':
            print("已取消提取")
            pause()
            sys.exit(0)

    # 设置输出目录
    if args.output:
        output_dir = Path(args.output).resolve()
    else:
        output_dir = input_dir / "提取结果"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 记录已存在的文件（用于去重）
    existing_files: Set[str] = set()

    # 统计
    total_files = 0

    print(f"\n{'='*50}")
    print(f"开始提取...")
    print(f"输出目录: {output_dir}")
    print(f"{'='*50}\n")

    for archive_path, file_path in all_matched:
        root_stem = get_archive_stem(archive_path)
        extracted = process_archive(
            archive_path, keyword, output_dir, existing_files, root_stem
        )
        total_files += len(extracted)

    # 输出统计
    print(f"\n{'='*50}")
    print(f"提取完成！")
    print(f"提取文件: {total_files} 个")
    print(f"输出目录: {output_dir}")
    print(f"{'='*50}")

    # 打开输出文件夹
    try:
        os.startfile(output_dir)
    except:
        pass

    # 暂停等待用户按键
    pause()


if __name__ == '__main__':
    main()
