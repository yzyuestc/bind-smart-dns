#!/bin/sh

set -e

echo "启动DNSCrypt代理..."

# 等待配置文件就绪
while [ ! -f /etc/dnscrypt-proxy/dnscrypt-proxy.toml ]; do
    echo "等待DNSCrypt配置文件..."
    sleep 2
done

# 创建必要的目录
mkdir -p /var/lib/dnscrypt-proxy
chown dnscrypt:dnscrypt /var/lib/dnscrypt-proxy

# 检查配置文件语法
if dnscrypt-proxy -check -config /etc/dnscrypt-proxy/dnscrypt-proxy.toml; then
    echo "✅ DNSCrypt配置检查通过"
else
    echo "❌ DNSCrypt配置检查失败"
    exit 1
fi

echo "DNSCrypt代理启动中..."
exec "$@"