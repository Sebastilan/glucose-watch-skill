# glucose-watch-skill

**做什么**:血糖提醒小技能(本机):读你自己导出的 CSV,或用手机小 App 读血糖 App 的通知栏读数,存本机时序,查最新值/趋势、高低提醒、周报。**是提醒不是诊断,不给用药建议,最终听专业医生。**

## 入口与参数
- `python3 skills/glucose-watch/glucose_watch.py 导入|录入|查|周报|阈值`(详见 skills/glucose-watch/SKILL.md)
- `python3 receiver/glucose_receiver.py [--host H --port P] [--显示口令]` 本机接收器
- `phone-listener/` Android 小 App 源码(用户自己编译、自己授权通知使用权)
- `./install.sh` 把技能装进认 SKILL.md 的助手(SKILLS_DIR 可改)

## 依赖与安装
Python ≥3.9,无第三方依赖;编译手机端需 Android SDK 34 + JDK 17 + gradle 8。

## 缺资源清单
| 资源 | 必需/可选 | 去哪拿 | 写进哪个变量 | 缺了的表现 |
|---|---|---|---|---|
| 血糖仪导出的 CSV | 二选一 | 你的血糖 App/官网导出 | 无 | 没数据可查 |
| 手机 + 血糖 App 通知栏读数 + 手机小 App | 二选一 | 自己编译 phone-listener | 小 App 界面里填 | 没有实时读数 |
| GLUCOSE_WATCH_HOME | 可选 | 自定数据目录 | GLUCOSE_WATCH_HOME | 默认 ~/.glucose-watch |
缺就问用户,不编造数据,不替用户登录任何账号,不抓包不逆向。

## 离线自检(验收命令,不联网不花钱)
`sh tests/test_all.sh`(rc=0 且打印 PASS 与 PASS-receiver;只用虚构数据与临时目录)

## 验证状态
- 已验证(2026-12-18):读文件那条全过;接收器+技能用模拟 POST 全过;phone-listener 在干净 gradle 环境编译通过。
- 未验证:phone-listener 在真机上的运行;除「安耐糖」(com.yuwell.cgm)外的血糖 App;厂商条款是否允许读通知——请用户自行确认。

## 已知限制
接收器明文 HTTP+口令,只放可信内网;不是报警器;后台常驻取决于手机系统。
