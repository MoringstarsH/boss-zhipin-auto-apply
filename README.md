# BOSS 自动沟通

这是一个面向 Codex 的 BOSS 直聘求职辅助技能：先建立并确认个人求职画像，再读取可见岗位信息、按画像评分，并在符合条件时执行“立即沟通”。

本项目通过 Kimi WebBridge 操作用户当前已登录的 BOSS 直聘页面，不使用 BOSS 私有 API、逆向接口或绕过验证码等风控机制。

## 功能

- 初始化、查看和更新个人求职画像
- 根据岗位文本和已确认画像进行确定性评分
- 检查每日沟通额度并记录成功沟通
- 通过 WebBridge 查看岗位、检查岗位详情和执行可见的“立即沟通”
- 在发送成功后停留在岗位列表页，避免误进入聊天页面

## 环境要求

- Windows、Python 3.9 或更高版本
- 已安装并运行 Kimi WebBridge
- 浏览器中已登录 BOSS 直聘，并能看到目标岗位页面
- 已将本目录作为 Codex skill 使用

安装依赖：

```powershell
python -m pip install -r requirements.txt
```

当前版本的脚本只使用 Python 标准库；如果仓库中没有 `requirements.txt`，可跳过这一步。

## 快速开始

### 1. 初始化求职画像

在仓库根目录执行：

```powershell
python scripts/profile_manager.py init
python scripts/profile_manager.py status
python scripts/profile_manager.py template
python scripts/profile_manager.py path
```

画像必须经过用户明确确认后才能用于岗位评分或自动沟通。个人信息默认保存在 Codex 用户目录，不会写入本仓库。也可以使用环境变量指定位置：

```powershell
$env:BOSS_ZHIPIN_PROFILE = "C:\\Users\\你的用户名\\.boss-zhipin-profile.json"
```

完成画像后，使用符合模板结构的 JSON 文件保存：

```powershell
python scripts/profile_manager.py save --input .\profile.json
python scripts/profile_manager.py show
python scripts/profile_manager.py status
```

不要把真实简历、手机号、身份证号或其他个人敏感信息提交到 Git 仓库。

### 2. 检查沟通额度

开始运行前检查当天剩余额度：

```powershell
python scripts/contact_log.py status
```

本地工作流每天最多记录 150 次成功沟通；如果 BOSS 页面显示的剩余额度更低，应以页面额度为准。

### 3. 检查 WebBridge

使用固定的 session 名称查询标签页：

```powershell
python scripts/webbridge_command.py list_tabs --session boss-auto-apply
```

查看页面快照：

```powershell
python scripts/webbridge_command.py snapshot --session boss-auto-apply
```

`webbridge_command.py` 会处理 Windows 下的中文参数编码。具体 WebBridge 安装、启动和连接方式请以本机 WebBridge 文档为准。

### 4. 评分岗位

可以直接传入文本：

```powershell
python scripts/score_job.py --text "Python 后端工程师，上海，3-5年经验，薪资 15-25K"
```

也可以从标准输入读取：

```powershell
Get-Content .\job.txt -Raw | python scripts/score_job.py
```

脚本会输出岗位是否通过、分数、匹配原因、风险词和排除词。只有画像已确认时才允许评分。

### 5. 操作岗位页面

```powershell
python scripts/boss_fast.py list --session boss-auto-apply
python scripts/boss_fast.py inspect --index 0 --session boss-auto-apply
python scripts/boss_fast.py click-card --index 0 --session boss-auto-apply
python scripts/boss_fast.py click-contact --index 0 --session boss-auto-apply
```

只有在岗位通过评分、页面安全检查通过、用户已在当前对话中要求自动沟通，并且额度充足时，才能执行 `click-contact`。

发送成功后只能选择“留在此页”。确认页面显示成功后，再记录一次：

```powershell
python scripts/contact_log.py record --job-key "岗位链接或岗位标题-公司名"
```

不要记录失败、重复或结果不明确的点击。

## 安全限制

- 只操作用户可见且已登录的 BOSS 直聘页面。
- 遇到验证码、滑块、登录失效、账号风险、异常访问或强制手机验证时立即停止。
- 不使用私有 API、逆向接口、并发抓取或批量点击。
- 不与同一岗位重复沟通。
- 每次只处理一个岗位，并等待页面反馈后再继续。
- `继续沟通` 会进入聊天页面，在本工作流中禁止点击；发送成功后选择 `留在此页`。
- 本项目只负责可见的“立即沟通”流程，不保证发送简历附件，除非 BOSS 页面明确显示并完成了对应流程。

## 目录说明

| 路径 | 说明 |
| --- | --- |
| `SKILL.md` | Codex 技能定义、工作流和安全边界 |
| `agents/openai.yaml` | 技能在 Codex 中的显示信息 |
| `references/profile-fields.md` | 求职画像字段和隐私边界 |
| `references/scoring-rules.md` | 岗位评分规则和报告格式 |
| `scripts/profile_manager.py` | 画像创建、校验、保存和状态查询 |
| `scripts/contact_log.py` | 每日成功沟通记录和额度控制 |
| `scripts/score_job.py` | 根据已确认画像给岗位评分 |
| `scripts/webbridge_command.py` | WebBridge 命令封装 |
| `scripts/boss_fast.py` | 岗位页面快速操作 |

## 许可证

仓库当前未单独声明许可证。如需公开分发或商用，请先补充许可证和相关合规说明。
