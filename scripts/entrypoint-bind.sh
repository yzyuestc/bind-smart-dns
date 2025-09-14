#!/bin/sh

set -e

echo "启动BIND DNS服务器..."

# 等待配置文件就绪
while [ ! -f /etc/bind/named.forwarder.china ]; do
    echo "等待中国域名配置文件..."
    sleep 2
done

# 检查配置文件语法
if named-checkconf /etc/bind/named.conf; then
    echo "✅ BIND配置语法检查通过"
else
    echo "❌ BIND配置语法检查失败"
    exit 1
fi

# 设置权限
chown -R bind:bind /var/cache/bind /var/lib/bind

echo "BIND DNS服务器启动中..."
exec "$@"