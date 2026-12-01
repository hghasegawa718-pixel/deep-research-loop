# 1.6.81 Reddit 归档时间窗口突破

联网核对 Arctic Shift 公开接口后确认，/api/comments/search 每次最多返回 100 条，但 after 与 before 接受 Unix 时间戳。新适配器 research_reddit_arctic_window.py 在两个方向按时间窗口分页并重叠一秒；每页原始 gzip 回执记录 URL、HTTP 状态、SHA-256 和行数。

线上帖子 1xtzyoo：177 页、8554 个唯一窗口节点；与旧 1.6.80 并集 9042 条按 ID 去重后为 9059 条，新增 17 条真实评论；平台 hint 为 9150，停止原因为 {"asc":"stagnant","desc":"empty_batch"}。PullPush 同帖按时间窗口复测返回 0 行，未贡献新增。升序最后一页是重复的末尾秒节点，降序为空批。

归档快照不是实时全量树，结果仍 complete=false。未读 Cookie、令牌、登录态或浏览器 profile，未绕验证码、轮换身份或地区限制。
