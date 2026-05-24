from DrissionPage import ChromiumPage
import csv
import time
import re  # 【新增】引入正则表达式模块

# 启动浏览器
dp = ChromiumPage()
url = '景点url'  #!!!!!! 替换为实际的携程景点评论页URL !!!!!!
print("正在打开网页...")
dp.get(url)
time.sleep(5) 

page = 1

with open('携程景点评论_极速版.csv', 'w', encoding='utf-8-sig', newline='', errors='ignore') as f:
    fieldnames = ['用户昵称', '评论内容', '评分', '发布时间', 'IP属地']
    csv_writer = csv.DictWriter(f, fieldnames=fieldnames) 
    csv_writer.writeheader()

    while True:
        print(f"\n--- 正在处理第 {page} 页 ---")
        
        # 快速下滑激活
        dp.scroll.down(1000)
        time.sleep(1.5)

        # 1. 抓取大框
        comment_items = dp.eles('css:div[class*="commentItem"]', timeout=2)
        if not comment_items:
            comment_items = dp.eles('css:[class*="Comment"]', timeout=1)

        print(f"当前页发现 {len(comment_items)} 条评论框，开始闪电解析...")

        page_data = [] 
        
        for item in comment_items:
            try:
                user_ele = item.ele('css:[class*="userNick"]', timeout=0.1) or item.ele('css:[class*="userName"]', timeout=0.1)
                nickname = user_ele.text if user_ele else '匿名用户'
                
                content_ele = item.ele('css:[class*="commentDetail"]', timeout=0.1) or item.ele('css:[class*="commentContent"]', timeout=0.1)
                content = content_ele.text if content_ele else ''
                
                if not content: 
                    continue
                    
                score_ele = item.ele('css:[class*="score"]', timeout=0.1)
                score = score_ele.text if score_ele else '无'

                # --- 【核心修复：采用正则无视排版，暴力提取时间和IP】 ---
                # 扩大匹配范围，不仅找 publishTime，也找包含底部信息的节点
                time_ele = item.ele('css:[class*="publishTime"]', timeout=0.1) or item.ele('css:[class*="commentTime"]', timeout=0.1) or item.ele('css:[class*="bottom"]', timeout=0.1)
                
                # 如果连特定的节点都找不到，直接把整个评论卡片的所有文字拿过来扫描
                raw_text = time_ele.text if time_ele else item.text
                
                publish_time = ''
                ip_location = '未知'
                
                # 1. 提取时间：匹配 YYYY-MM-DD 或 YYYY/MM/DD 等格式
                date_match = re.search(r'\d{4}[-./]\d{1,2}[-./]\d{1,2}', raw_text)
                if date_match:
                    publish_time = date_match.group()
                    
                # 2. 提取IP：匹配 "IP属地：湖北" 或 "IP属地上海" （支持带冒号或不带冒号）
                ip_match = re.search(r'IP属地[：:\s]*([\u4e00-\u9fa5]+)', raw_text)
                if ip_match:
                    ip_location = ip_match.group(1)
                # --------------------------------------------------------
                
                page_data.append({
                    '用户昵称': nickname.strip(),
                    '评论内容': content.replace('\n', ' ').replace('\r', ' ').strip(), 
                    '评分': score.strip(),
                    '发布时间': publish_time.strip(),
                    'IP属地': ip_location.strip()
                })
                
            except Exception as e:
                continue
                
        # 2. 批量写入硬盘
        if page_data:
            csv_writer.writerows(page_data)
            f.flush()
            print(f" 第 {page} 页成功写入 {len(page_data)} 条数据！")
        else:
            print(f" 第 {page} 页未能提取到有效文本，跳过。")

        # 3. 闪电翻页
        next_btn = dp.ele('css:.ant-pagination-next', timeout=1) or dp.ele('text:下一页', timeout=1)
        
        if next_btn and 'disabled' not in next_btn.attrs.get('class', []):
            try:
                dp.scroll.to_see(next_btn)
                time.sleep(0.3)
                dp.run_js('arguments[0].click();', next_btn)
                page += 1
                time.sleep(2.5) 
            except:
                break
        else:
            print("到最后一页或未找到翻页键。")
            break

print("爬取结束！")