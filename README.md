# glucose-watch · 血糖提醒小技能(本机、不联网)

读你自己从动态血糖仪 App/官网**导出的 CSV**,或用手机小 App 读通知栏读数 → 存本机 → 看最新值与趋势 → 高低提醒 → 每周小结。可作为技能装进 WorkBuddy 等认 SKILL.md 的助手,也可单独命令行用。

> **是提醒,不是诊断。** 不给用药建议,不替代医生;阈值请按医生建议设置。读数延迟、传感器误差都可能存在,身体不适以实际感受和医生意见为准。

## 装与用
```sh
./install.sh                      # 装进 ~/.workbuddy/skills/glucose-watch(SKILLS_DIR 可改)
python3 skills/glucose-watch/glucose_watch.py 导入 导出.csv
python3 skills/glucose-watch/glucose_watch.py 查
python3 skills/glucose-watch/glucose_watch.py 周报
sh tests/test_all.sh              # 自测,造虚构数据,临时目录
```
只需 Python ≥3.9,无第三方依赖。

## 两种取数方式
**A. 导出文件(已逐步实测)** 读你自己从血糖仪 App/官网导出的 CSV,见上面的「装与用」。

**B. 助手主动取数:读手机通知栏(本包新增)**
```
血糖 App 的通知栏读数 → 手机上的小 App(phone-listener/)→ 你电脑上的接收器(receiver/glucose_receiver.py)→ 同一个本机时序库 → 技能「查/周报」
```
- 电脑:`python3 receiver/glucose_receiver.py --host 0.0.0.0`(默认只听 127.0.0.1;手机要连须你显式放开,并只在可信的家庭/办公室内网用,见下);`--显示口令` 取口令。
- 手机:自己用 Android Studio/gradle 编译 `phone-listener/`(`gradle assembleDebug`),装到**你自己的手机**,在小 App 里填接收器地址、口令、血糖 App 包名,再点按钮到系统设置里**由你自己**打开「通知使用权」。小 App 只读你填的那个 App 的通知文字,取出 mmol/L(或 mg/dL 换算)后 POST 给你的接收器;不读别的 App,不联网到别处。
- **不登录任何厂商账号、不逆向、不抓包、不连传感器**:只读通知栏上已经显示的文字。
- 接收器是明文 HTTP + 口令:**只放在可信内网**,不要映射到公网;要跨网请自己套 VPN/反向代理加密。接收器不写日志,读数只落 `~/.glucose-watch/`(0600)。

### 已验证到哪一步(如实)
| 环节 | 状态 |
|---|---|
| 手机小 App 源码 | 在干净的 gradle 环境**编译通过**(出 debug APK) |
| 接收器 + 技能(模拟手机 POST 虚构读数) | **自动测试通过**(`tests/test_receiver.sh`:存、去重、mg/dL 换算、口令错被拒、技能「查」读到) |
| 通知文字的解析规则 | 从作者自用的另一套实现(直接读「安耐糖」通知)沿用,该实现在作者手机上长期跑过;**本包这个独立小 App 本身没有在真机上测过** |
| 支持的血糖 App | 只写用过的:**安耐糖(包名 `com.yuwell.cgm`)**,通知文字里带 `x.x mmol/L`。别的 App 通知格式未验证,可在小 App 里改包名自行试,认不出数就忽略 |

### 厂商条款
**没有查到安耐糖用户协议原文可供核对**,本包无法替你判断「读自己手机通知栏上的显示文字、转存到自己电脑」是否符合其条款与所在地规定,**请自行确认**。本包不涉及登录、接口或传感器。

### 局限
- 取决于血糖 App 是否持续往通知栏发读数、系统是否让后台监听常驻(部分国产系统需在省电设置里允许后台);断线期间的读数不补传。
- 不是实时监测设备,**不可当报警器依赖**。

## 隐私
数据只存 `~/.glucose-watch/`(0600)。仓库里不含任何真实健康数据。示例数据全部虚构(examples/make_sample.py,日期为 2030 年)。

## 许可
MIT,见 LICENSE(Copyright Sebastilan)。
