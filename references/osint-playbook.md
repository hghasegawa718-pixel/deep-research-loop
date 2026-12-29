# 侦探模式（OSINT Playbook）

> 给 AI agent 的公开信息调查方法论。工具在 `scripts/adapters/misc/research_*.py`，
> 本文件定义**怎么用、怎么判、怎么报**。所有动作仅限公开信息、只读。

## 一、侦探三原则

1. **证据链而非结论**：每个断言挂「来源 URL + 抓取时间 + 置信度（高/中/低）+ 复现命令」。
2. **负面证据也是证据**：查无结果要记录「查了哪些源、为什么没命中」（AWR 的 boundaary receipts 就是干这个的）。
3. **交叉验证**：单一工具的命中是线索，≥2 个独立来源一致才升级为「事实」。

## 二、按目标类型选链（拿到线索先查这张表）

### 1. 用户名（username）
```
第 1 步  research_sherlock.py <username>      400+ 站点快速扫（10 秒级）
第 2 步  research_maigret.py <username>       3000+ 站点深度 + profile 解析
第 3 步  research_wmn.py <username>           whatsmyemail 站点补充
判定    两工具都命中 → 高置信；仅 sherlock 命中 → 中（有假阳性风险）
注意    Sherlock 的假阳性：目标站点返回 200 的软 404 会被误报——必须对命中 URL
        做第二次正文抓取验证（用 research_extract.py 拉正文，确认页面真含该用户名）
```

### 2. 邮箱（email）
```
第 1 步  research_holehe.py <email>           注册枚举（哪些站有账号）
第 2 步  research_gravatar.py <email>         Gravatar 头像/资料（md5 寻址）
第 3 步  research_openosint.py email <email>  泄露面 + 域关联（若已装）
判定    注册命中 + 头像存在 → 该邮箱真实活跃；只有 holehe 命中 → 中
```

### 3. 域名 / IP（domain / ip）
```
第 1 步  research_domain_recon.py <domain>    子域枚举（theHarvester 链）
第 2 步  whois <domain>（系统命令；本包不提供 research_whois.py）  注册信息（隐私保护常见）
第 3 步  research_openosint.py domain <domain> DNS/证书/Shodan 面（若已装）
第 4 步  research_public_source_reader.py <url>  官网正文（主体识别）
判定    WHOIS 隐私保护是常态——注册人不可得不算失败，改走「基础设施指纹」：
        证书 SAN、托管商、CDN、NS 记录、页面技术栈
```

### 4. 照片 / 图像（photo）
```
方向 A  反向图搜（无 API 时）：取图 → research_mdream/trafilatura 拿页面上下文 → 人工核验
方向 B  EXIF 检查：本地图片先跑元数据提取（PIL EXIF）
纪律    人脸不识别、不跨库匹配——只做「图像内容 → 场景/文字/地标」推断
```

### 5. 组织 / 公司（org）
```
第 1 步  research_primary_sources.py <org>    SEC EDGAR / WorldBank / GitHub org
第 2 步  research_domain_recon.py <域名>      基础设施
第 3 步  research_global_breadth.py <关键词>  GDELT 多语种新闻
判定    工商/监管文件 > 官网自述 > 媒体转述（置信度递减）
```

### 6. 钱包 / 链上（wallet）
```
只读：区块浏览器公开页（research_extract.py 拉取）
纪律：不用任何需要私钥/签名的接口；只记录地址间资金流与时间线
```

## 三、证据记录格式（每个发现一条）

```json
{
  "claim": "目标 username 在 GitHub 存在同名账号",
  "source": "https://github.com/<username>",
  "fetched_at": "2026-12-14T13:00:00+08:00",
  "method": "research_sherlock.py <username> + 正文二次验证",
  "confidence": "high",
  "negative_evidence": false,
  "notes": "头像与目标公开照片一致（人工核对），仓库活跃度 2024-2026"
}
```

**negative_evidence=true** 的条目同样入账：`"claim": "在 400+ 站点未发现该 username"`。

## 四、报告结构（侦探交付物）

```
1. 目标与范围（谁/什么、授权边界、时间窗口）
2. 关键发现（按置信度排序，每条挂证据 ID）
3. 证据图谱（nodes=实体, edges=关系+证据ID）——用 research_dashboard.py 渲染
4. 负面证据清单（查过但没命中的源）
5. 置信度声明 + 未解问题（明确说「不知道」的部分）
```

## 五、防误判清单（每次报告前自检）

- [ ] Sherlock/Maigret 的每个命中都做了正文二次验证？
- [ ] WHOIS 隐私保护被误报为「无注册人」了吗？
- [ ] 同名不同人（常见姓名）做了 ≥2 条独立特征交叉吗？
- [ ] 所有时间戳用同一时区？
- [ ] 负面证据写了吗？
- [ ] 有没有把「软 404」当命中？

## 六、工具就绪检查（agent 开跑前）

```bash
python scripts/adapters/misc/research_sherlock.py --check      # 工具可用性
python scripts/adapters/misc/research_maigret.py --check
python scripts/adapters/misc/research_holehe.py --check
python scripts/adapters/misc/research_openosint.py --health    # 新：16 合一
```
未装时输出 NEEDS_SETUP + vendor 路径提示（`vendor/runtime/osint` 已随包分发时直接可用）。
