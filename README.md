# 酒价簿 · 独立服务器版

适用于 Ubuntu 24.04、Python 3.12 和 systemd。无需 Docker、GitHub 或外部数据库。请用有 sudo 权限的普通用户，在英文路径下安装。在服务器执行以下命令。

```bash
sudo apt-get update
sudo apt-get install -y python3-venv git
git clone https://github.com/guodong900810/jd-watch.git
cd jd-watch
bash install.sh
nano .env
bash service.sh
```

安装会下载 Chromium 及系统依赖，首次生成 .env。记下 ADMIN_PASSWORD，登录用户名为 admin。配置不加引号，修改后执行 sudo systemctl restart jd-watch。不要把 .env 或 data.json 公开。

- 微信推送填写 PUSHPLUS_TOKEN（https://www.pushplus.plus/ 取得）。商品名称、价格和链接会交给该平台。若同时填写邮件，优先使用微信。
- 邮件填写 SMTP_HOST、SMTP_USER（邮箱地址）、SMTP_PASS（授权码），要求 SSL 465。MAIL_TO 留空时发给自己。
- 不配置通知也能记录价格。登录后点击“测试通知”，确认收到。

## 从自己的电脑打开

在自己电脑终端执行下列命令，替换用户名和主机地址。

```bash
ssh -N -L 8787:127.0.0.1:8787 用户名@服务器地址
```

保持该窗口打开，访问 http://127.0.0.1:8787/ 。关闭隧道不影响后台检查。无需对外开放 8787。若需要用域名访问，请用 HTTPS 反向代理到本机端口。管理后台使用 HTTP Basic 登录，禁止用明文 HTTP 暴露到公网。

## 使用与维护

粘贴京东商品编号或 item.jd.com、item.m.jd.com 商品详情页链接。遇到短网址先打开复制最终商品地址。设定当前规格的整件价格。相同编号覆盖旧设置。删除商品时一起删除其历史。管理界面每 15 秒刷新。独立版只使用自己的数据，不会自动读取旧版网页清单。

启动、保存商品、手动检查都会触发扫描。正常每 300 秒开始一轮，逐件访问，不并发重叠。商品过多或请求慢会延迟。只读取公开页面，遇到登录、验证、地区差异或页面变化可能失败，价格也可能与券后价不同。请先用一款商品对照页面核验。首次读价失败和连续第 3 次失败会尝试通知。首次低于或等于目标价提醒，回升后再次达标重新提醒。30 天统计按成功采样计算。

- 日志用 `sudo journalctl -u jd-watch -f` 查看。停止并取消自启用 `sudo systemctl disable --now jd-watch`。
- 备份项目下的 data.json 和 .env。恢复前停止服务。不要同时运行多个进程。
- 无 systemd 可在安装后运行 `.venv/bin/python server.py`，需自行保持进程运行。
- 测试用 `.venv/bin/python test_watch.py` 和 `.venv/bin/python test_server.py`，不会向真实用户发消息。
