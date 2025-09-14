#!/usr/bin/env python3
"""
DNSmasq 到 BIND 配置转换器 - Docker版本
"""

import os
import re
import subprocess
import logging
import shutil
from pathlib import Path
import tempfile
import requests
import zipfile

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DnsmasqToBindConverter:
    def __init__(self):
        # 每次都使用新的临时目录
        temp_dir = Path(tempfile.mkdtemp(prefix="dnsmasq-"))
        self.dnsmasq_dir = temp_dir / "dnsmasq-china-list"
        self.bind_zone_file = Path(os.getenv('BIND_CONFIG_FILE', '/etc/bind/named.forwarder.china'))
        self.dns_server = os.getenv('DNS_SERVER', '114.114.114.114')
        self.git_repo = "https://github.com/felixonmars/dnsmasq-china-list.git"
        self.forward_zones = set()
        self.temp_dir = temp_dir  # 保存临时目录引用以便清理

    def __del__(self):
        """清理临时目录"""
        if hasattr(self, 'temp_dir') and self.temp_dir.exists():
            try:
                shutil.rmtree(self.temp_dir)
            except:
                pass

    def download_dnsmasq_china_list(self):
        """下载 dnsmasq-china-list 仓库"""
        logger.info(f"开始下载 dnsmasq-china-list 到 {self.dnsmasq_dir}")
        
        # 确保目录存在
        self.dnsmasq_dir.mkdir(parents=True, exist_ok=True)
        
        # 使用 git clone
        try:
            result = subprocess.run(
                ["git", "clone", "--depth", "1", self.git_repo, str(self.dnsmasq_dir)],
                capture_output=True,
                text=True,
                timeout=300,
                check=True
            )
            logger.info("Git clone成功")
        except subprocess.CalledProcessError as e:
            logger.error(f"Git clone失败: {e.stderr}")
            raise RuntimeError("下载dnsmasq-china-list失败")
    
    def _clone_repository(self):
        """克隆git仓库"""
        if self.dnsmasq_dir.exists():
            shutil.rmtree(self.dnsmasq_dir)
        
        try:
            subprocess.run(
                ["git", "clone", self.git_repo, str(self.dnsmasq_dir)],
                check=True,
                capture_output=True
            )
            logger.info("Git仓库克隆成功")
        except subprocess.CalledProcessError as e:
            logger.error(f"Git克隆失败: {e}")
            self.download_from_github_api()
    
    def download_from_github_direct(self):
        """直接从GitHub仓库下载（不使用Releases API）"""
        logger.info("直接从GitHub仓库下载")
        
        import requests
        import zipfile
        import tempfile
        
        temp_dir = Path(tempfile.mkdtemp(prefix="dnsmasq-"))
        zip_path = temp_dir / "dnsmasq-china-list.zip"
        
        try:
            # 直接下载仓库的zip文件
            download_url = "https://github.com/felixonmars/dnsmasq-china-list/archive/refs/heads/master.zip"
            logger.info(f"下载: {download_url}")
            
            # 下载zip文件
            with requests.get(download_url, stream=True, timeout=30) as r:
                r.raise_for_status()
                with open(zip_path, 'wb') as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        f.write(chunk)
            
            # 解压文件
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(temp_dir)
            
            # 找到解压后的目录
            extracted_dirs = list(temp_dir.glob("dnsmasq-china-list-*"))
            if extracted_dirs:
                # 删除旧目录（如果存在）
                if self.dnsmasq_dir.exists():
                    shutil.rmtree(self.dnsmasq_dir)
                # 移动文件到目标目录
                shutil.move(str(extracted_dirs[0]), str(self.dnsmasq_dir))
                logger.info("GitHub直接下载完成")
            else:
                raise RuntimeError("解压后未找到预期的目录结构")
                
        except Exception as e:
            logger.error(f"GitHub直接下载失败: {e}")
            # 尝试使用git clone作为备用方案
            self._clone_with_git()
        finally:
            # 清理临时文件
            if zip_path.exists():
                zip_path.unlink()
            if temp_dir.exists():
                shutil.rmtree(temp_dir, ignore_errors=True)

    def _clone_with_git(self):
        """使用git clone作为备用方案"""
        logger.info("尝试使用git clone")
        
        if self.dnsmasq_dir.exists():
            shutil.rmtree(self.dnsmasq_dir)
        
        try:
            result = subprocess.run(
                ["git", "clone", self.git_repo, str(self.dnsmasq_dir)],
                capture_output=True,
                text=True,
                timeout=300,
                check=True
            )
            logger.info("Git clone成功")
        except subprocess.CalledProcessError as e:
            logger.error(f"Git clone失败: {e.stderr}")
            raise RuntimeError("所有下载方法都失败了")

    def download_dnsmasq_china_list(self):
        """下载或更新 dnsmasq-china-list 仓库"""
        logger.info("开始下载/更新 dnsmasq-china-list")
        
        # 如果目录已存在，先删除
        if self.dnsmasq_dir.exists():
            try:
                shutil.rmtree(self.dnsmasq_dir)
                logger.info("已清理旧目录")
            except Exception as e:
                logger.warning(f"清理目录失败: {e}")
        
        # 确保目录存在
        self.dnsmasq_dir.mkdir(parents=True, exist_ok=True)
        
        # 首先尝试直接下载
        try:
            self.download_from_github_direct()
        except Exception as e:
            logger.warning(f"直接下载失败: {e}")
            # 备用方案：使用git clone
            self._clone_with_git()
    def parse_dnsmasq_files(self):
        """解析dnsmasq配置文件"""
        if not self.dnsmasq_dir.exists():
            raise FileNotFoundError(f"DNSmasq目录不存在: {self.dnsmasq_dir}")
            
        domain_pattern = re.compile(r'server=/([^/]+)/.*')
        
        for conf_file in self.dnsmasq_dir.glob("*.conf"):
            try:
                with open(conf_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#'):
                            match = domain_pattern.match(line)
                            if match:
                                domain = match.group(1)
                                if not domain.endswith('.'):
                                    domain += '.'
                                self.forward_zones.add(domain)
            except Exception as e:
                logger.warning(f"解析文件 {conf_file} 时出错: {e}")
        
        logger.info(f"共提取 {len(self.forward_zones)} 个域名")
    
    def generate_bind_config(self):
        """生成BIND配置"""
        self.bind_zone_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(self.bind_zone_file, 'w', encoding='utf-8') as f:
            f.write("// 中国域名转发配置 - 自动生成\n")
            f.write("// 请勿手动编辑\n\n")
            
            for domain in sorted(self.forward_zones):
                f.write(f'zone "{domain}" {{\n')
                f.write(f'    type forward;\n')
                f.write(f'    forwarders {{ {self.dns_server}; }};\n')
                f.write(f'}};\n\n')
        
        logger.info(f"BIND配置文件已生成: {self.bind_zone_file}")
    
    def reload_bind(self):
        """重新加载BIND配置"""
        try:
            # 尝试连接到BIND容器重新加载
            result = subprocess.run(
                ["rndc", "-s", "bind-dns", "reload"],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0:
                logger.info("BIND配置重新加载成功")
            else:
                logger.warning(f"rndc reload失败: {result.stderr}")
        except Exception as e:
            logger.error(f"重新加载BIND配置时出错: {e}")
    
    def run(self):
        """运行完整流程"""
        try:
            self.download_dnsmasq_china_list()
            self.parse_dnsmasq_files()
            self.generate_bind_config()
            self.reload_bind()
            logger.info("✅ 转换和加载完成!")
            return True
        except Exception as e:
            logger.error(f"❌ 处理失败: {e}")
            return False

if __name__ == "__main__":
    converter = DnsmasqToBindConverter()
    success = converter.run()
    exit(0 if success else 1)
