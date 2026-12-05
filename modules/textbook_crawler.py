"""教材第 10 章 Requests + BeautifulSoup 爬虫采集示例。"""

from __future__ import annotations

import argparse
import json
import re
import warnings
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from modules.collector import collect_poems
from modules.config import RAW_DIR

REPO_PAGE = "https://github.com/chinese-poetry/chinese-poetry"
TANG_PAGE = REPO_PAGE + "/tree/master/%E5%85%A8%E5%94%90%E8%AF%97"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; textbook-crawler/1.0)"}
TANG_FILE_RE = re.compile(r"poet\.tang\.(\d+)\.json$")


def get_response(url: str, timeout: int = 30, **kwargs) -> requests.Response:
    """按教材写法发起 GET 请求；本地证书链异常时回退到公开数据请求。"""
    try:
        response = requests.get(url, headers=HEADERS, timeout=timeout, **kwargs)
    except requests.exceptions.SSLError:
        warnings.warn("SSL 证书链不可用，临时关闭校验以读取公开开源数据。", RuntimeWarning)
        response = requests.get(url, headers=HEADERS, timeout=timeout, verify=False, **kwargs)
    response.raise_for_status()
    return response


def get_html(url: str) -> str:
    response = get_response(url)
    response.encoding = response.apparent_encoding
    return response.text


def parse_tang_json_links(html: str, page_url: str = TANG_PAGE) -> list[str]:
    """用 BeautifulSoup 从目录页中找出 poet.tang.*.json 链接。"""
    soup = BeautifulSoup(html, "html.parser")
    links = {
        urljoin(page_url, anchor["href"])
        for anchor in soup.find_all("a", href=True)
        if "/blob/" in anchor["href"] and TANG_FILE_RE.search(anchor["href"])
    }
    if not links:
        folder = page_url.rsplit("/tree/master/", 1)[-1]
        numbers = sorted({int(number) for number in re.findall(r"poet\.tang\.(\d+)\.json", html)})
        links = {
            f"{REPO_PAGE}/blob/master/{folder}/poet.tang.{number}.json"
            for number in numbers
        }
    return sorted(links, key=lambda url: int(TANG_FILE_RE.search(url).group(1)))


def to_raw_url(blob_url: str) -> str:
    """把 GitHub blob 页面地址转换成 raw 文件地址。"""
    if "/blob/" not in blob_url:
        return blob_url
    prefix, rest = blob_url.split("/blob/", 1)
    return "https://raw.githubusercontent.com" + prefix.split("github.com", 1)[-1] + "/" + rest


def crawl_tang_poems(output_dir: Path = RAW_DIR / "textbook_crawl", max_files: int | None = 10) -> Path:
    """爬取开源唐诗 JSON，按教材方法清洗后生成 poems_raw.json。"""
    output_dir.mkdir(parents=True, exist_ok=True)
    html = get_html(TANG_PAGE)
    links = parse_tang_json_links(html)
    if max_files:
        links = links[:max_files]
    if not links:
        raise RuntimeError("没有从目录页解析到 poet.tang.*.json 链接。")

    downloaded = []
    for index, blob_url in enumerate(links, 1):
        raw_url = to_raw_url(blob_url)
        filename = raw_url.rsplit("/", 1)[-1]
        target = output_dir / filename
        print(f"[{index}/{len(links)}] 下载 {filename}")
        response = get_response(raw_url, timeout=60)
        data = response.json()
        target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        downloaded.append(filename)

    poems_path = output_dir / "poems_raw.json"
    poems = collect_poems(raw_dir=output_dir, output_path=poems_path)
    manifest_path = output_dir / "source_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest.update(
        {
            "collection_method": "requests + BeautifulSoup（教材第 10 章网页爬虫方法）",
            "crawled_from": TANG_PAGE,
            "downloaded_files": downloaded,
            "poem_count": len(poems),
        }
    )
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"完成：{len(poems)} 首诗文 -> {poems_path}")
    return poems_path


def main() -> None:
    parser = argparse.ArgumentParser(description="按教材 Requests + BeautifulSoup 方法采集开源唐诗")
    parser.add_argument("--output-dir", type=Path, default=RAW_DIR / "textbook_crawl")
    parser.add_argument("--max-files", type=int, default=10)
    args = parser.parse_args()
    crawl_tang_poems(args.output_dir, args.max_files)


if __name__ == "__main__":
    main()
