#!/bin/sh

# 等待配置文件就绪
echo "等待配置文件就绪..."
while [ ! -f /etc/bind/named.forwarder.china ]; do
    sleep 2
done

# 检查配置文件语法
echo "检查BIND配置语法..."
named-checkconf /etc/bind/named.conf

if [ $? -eq 0 ]; then
    echo "✅ BIND配置语法检查通过"
else
    echo "❌ BIND配置语法检查失败"
    exit 1
fi

# 设置权限
chown -R bind:bind /var/cache/bind /var/lib/bind

echo "启动BIND DNS服务器..."
exec "$@"