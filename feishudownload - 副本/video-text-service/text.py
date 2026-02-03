#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量测试脚本 - 只保存输入和输出
"""
import requests
import json
import time
import datetime
from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

API_BASE_URL = "http://27.159.92.156:5555/"
API_TIMEOUT = 90


class APITester:
    """API测试类"""
    
    def __init__(self, base_url: str = API_BASE_URL, timeout: int = API_TIMEOUT):
        self.base_url = base_url
        self.timeout = timeout
        self.session = requests.Session()
    
    def check_service(self) -> bool:
        """检查服务是否可用"""
        try:
            response = self.session.get(f"{self.base_url}/", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def test_compliance_check(self, text: str) -> Dict:
        """测试合规检测接口（详情接口）"""
        payload = {
            "text": text
        }
        
        try:
            start_time = time.time()
            response = self.session.post(
                f"{self.base_url}/api/v1/text/rewrite",
                json=payload,
                timeout=self.timeout
            )
            elapsed_time = time.time() - start_time
            
            if response.status_code == 200:
                result = response.json()
                # 转换为统一格式，方便format_result函数处理
                result['response_time'] = elapsed_time
                result['status_code'] = response.status_code
                return result
            else:
                return {
                    'status_code': response.status_code,
                    'error': response.text,
                    'response_time': elapsed_time
                }
        except Exception as e:
            return {
                'status_code': 0,
                'error': str(e),
                'response_time': 0
            }


def format_result(test_index: int, input_text: str, result: Dict) -> str:
    """格式化测试结果 - 保存完整的检测详情"""
    output_lines = []
    output_lines.append("=" * 80)
    output_lines.append(f"测试 #{test_index}")
    output_lines.append("=" * 80)
    
    # 保存原文
    output_lines.append("\n【原文】")
    output_lines.append(input_text)
    
    if result.get('status_code') == 200:
        # 合规状态
        is_compliant = result.get('is_compliant', False)
        output_lines.append(f"\n【合规状态】")
        output_lines.append("✅ 合规" if is_compliant else "❌ 不合规")
        
        # 违规信息
        violations = result.get('violations', [])
        if violations:
            output_lines.append(f"\n【违规信息】共 {len(violations)} 条")
            for i, violation in enumerate(violations, 1):
                output_lines.append(f"\n违规 {i}:")
                output_lines.append(f"  规则名称: {violation.get('rule_name', 'N/A')}")
                output_lines.append(f"  规则描述: {violation.get('rule_description', 'N/A')}")
                output_lines.append(f"  匹配内容: {violation.get('matched_content', 'N/A')}")
                output_lines.append(f"  改写建议: {violation.get('suggestion', 'N/A')}")
        else:
            output_lines.append("\n【违规信息】无违规")
        
        # 改写后文本
        rewritten_text = result.get('rewritten_text', '')
        if rewritten_text:
            output_lines.append("\n【改写后文本】")
            output_lines.append(rewritten_text)
        else:
            output_lines.append("\n【改写后文本】")
            output_lines.append("(未提供改写文本)")
        
        # 详细分析
        analysis = result.get('analysis', '')
        if analysis:
            output_lines.append("\n【详细分析】")
            output_lines.append(analysis)
        
        # 匹配的规则
        matched_rules = result.get('matched_rules', [])
        if matched_rules:
            output_lines.append(f"\n【匹配的规则】共 {len(matched_rules)} 条")
            for i, rule in enumerate(matched_rules[:5], 1):  # 只显示前5条
                rule_name = rule.get('name', rule.get('rule_name', 'N/A'))
                rule_desc = rule.get('description', rule.get('rule_description', 'N/A'))
                score = rule.get('score', 'N/A')
                output_lines.append(f"  规则 {i}: {rule_name} (相似度: {score})")
                if rule_desc:
                    output_lines.append(f"    描述: {rule_desc}")
        
        # 匹配的敏感词
        matched_sensitive_words = result.get('matched_sensitive_words', [])
        if matched_sensitive_words:
            output_lines.append(f"\n【匹配的敏感词】共 {len(matched_sensitive_words)} 个")
            words_list = []
            for word_info in matched_sensitive_words[:10]:  # 只显示前10个
                word = word_info.get('word', word_info.get('word_text', 'N/A'))
                score = word_info.get('score', 'N/A')
                words_list.append(f"{word}({score})")
            output_lines.append("  " + ", ".join(words_list))
        
        # 检索信息
        retrieval_info = result.get('retrieval_info', {})
        if retrieval_info:
            output_lines.append("\n【检索信息】")
            output_lines.append(f"  检索方法: {retrieval_info.get('method', 'N/A')}")
            output_lines.append(f"  是否重排序: {retrieval_info.get('reranking', False)}")
            output_lines.append(f"  是否查询扩展: {retrieval_info.get('query_expansion', False)}")
            output_lines.append(f"  敏感词数量: {retrieval_info.get('sensitive_words_count', 0)}")
            output_lines.append(f"  规则数量: {retrieval_info.get('rules_count', 0)}")
        
        # 响应时间
        response_time = result.get('response_time', 0)
        if response_time:
            output_lines.append(f"\n【响应时间】{response_time:.2f}秒")
    else:
        # 如果请求失败，只保存错误信息
        output_lines.append("\n【错误】")
        output_lines.append(f"状态码: {result.get('status_code', 'N/A')}")
        output_lines.append(f"错误信息: {result.get('error', '未知错误')}")
    
    output_lines.append("\n")
    return "\n".join(output_lines)


def main():
    """主测试函数"""
    # 创建输出文件
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    output_filename = f"test_results_{timestamp}.txt"
    
    print("=" * 60)
    print("RAG合规检测系统 - 合规检测批量测试（并发版）")
    print("=" * 60)
    print(f"接口: /api/v1/compliance/check")
    print(f"结果将保存到: {output_filename}")
    
    tester = APITester()
    
    # 检查服务
    print("\n【检查服务状态】")
    if not tester.check_service():
        print("❌ 服务不可用，请先启动API服务")
        print("   启动命令: uvicorn main_rag_enhanced:app --host 0.0.0.0 --port 8000 --reload")
        return
    print("✅ 服务正常")
    
    # 并发配置
    max_workers = 10  # 并发线程数，可根据API服务器性能调整
    print(f"并发线程数: {max_workers}")
    
    # 测试数据（用户提供的一百条文本）
    test_texts = [
        "体重秤数字纹丝不动，肚子却鼓得像皮球？这不是你不够努力！伦敦大学研究证实，便秘人群减脂速度比正常人慢42%。今天教你三个科学方法，从根源疏通代谢通道。早餐用15克洋车前子壳粉冲泡300ml温水，相当于吃掉8个苹果的膳食纤维量，给肠道铺上天然保护膜。下午搭配含100亿CFU动物双歧杆菌的饮品，实验数据显示这种专利益生菌提升53%的油脂分解效率。睡前用45度生姜水泡脚15分钟，水面必须没过三阴交穴位。这套组合拳实测使用3天，93%的人排便规律明显改善，腰围平均缩减3厘米。三个方法分别从菌群平衡、纤维补充、血液循环三个维度形成闭环，不仅能快速见效，更能养成真正的易瘦体质。记住，代谢通道畅通才是持续燃脂的核心驱动力！",
        "整天心烦气躁睡不着？记性越来越差？（痛心表情）这些信号在提醒你要及时调理！科学证实身心失衡会导致多种不适。第一招食补筑基：早餐南瓜小米粥，下午换成核桃芝麻糊；第二招呼吸训练：每天15分钟深呼吸，阳台摆两盆薄荷草；第三招睡前仪式：中药包热敷后颈，听着轻音乐入眠。这套方法通过调节自主神经和内分泌系统，像园丁培育植物那样重建身体的昼夜节律。坚持十四天，入睡时间能缩短40%，情绪波动减少60%。",
        "每次拉开抽屉就想吃零食？奶茶甜点的诱惑总让减肥计划崩盘。营养师揭秘：大脑渴望的其实是口感而非热量本身。方案一用黑咖啡兑全脂牛奶，1:3比例还原丝滑奶香，咖啡因还能促进代谢；方案二将无糖酸奶加5克生可可粉搅拌，浓稠质地满足甜品欲，可可多酚帮助控制食欲。这些替代方案既保留快乐因子，又通过营养成分重塑饮食习惯。当身体适应低糖状态后，对高热量零食的渴望自然消退。",
        "姐妹们冬天手脚冰凉的苦我太懂了，穿三双袜子还像在冰窖？其实这跟气血循环有关，今天三个食补方子让你从内暖到外。体质虚寒主因是气血运行不畅。第一道羊肉胡萝卜汤：焯水羊肉片去腥，搭配富含β-胡萝卜素的胡萝卜丝煮汤面。第二道姜枣苹果茶：苹果片红枣生姜红糖煮出琥珀色茶汤。第三道酒酿阿胶羹：小圆子煮透后加酒酿和阿胶粉，滋补效果加倍。羊肉温补提升阳气，红枣红糖促进气血生成，阿胶粉温和滋养不燥热。建议早餐或下午茶时段饮用，持续一周就能感受由内而外的暖意。",
        "你有没有减脂时胸部先瘦的困扰？别再被局部减脂谣言骗了！今天揭秘科学减脂真相。科学证明减脂只能整体进行无法局部瘦身，水肿虚胖常因湿气积累引起，喝温水帮助排出湿气避免冷饮加重问题。选择水朱雀汤蛋花汤等温性食物补充水分促进新陈代谢，坚持整体规划和水分管理逐步改善体态。",
        "姐妹们秋冬手脚像冰块？被窝暖不热还总失眠？试试这碗传承百年的养生秘方！精选红豆莲子配燕麦米，提前浸泡锁住营养，红枣枸杞点睛之笔。重点来了：600毫升清水搭配破壁机米糊模式，智能控温保留食材活性。每天早晚来一杯，富含铁元素加速循环，膳食纤维促进代谢。关键要连续喝满14天，你会发现手脚自带暖宝宝，夜醒次数越来越少，特殊时期也能安稳度过。这种食疗方式比药补更温和，从内而外滋养才是养生真谛！",
        "健身坚持难？零基础也能安全启动！试试帕梅拉10分钟趣味舞蹈热身，动作简单欢乐，快速激活全身。进阶执行60分钟高效训练：动态热身坡度0升到12速度5到6.5活动关节肌肉。间歇燃脂阶段每4分钟一组，前2分钟坡度15速度5高强度燃脂，后2分钟坡度12速度4.5恢复循环10组。最后放松拉伸坡度8速度3行走重点放松腿臀。设计循序渐进降低受伤风险，趣味入门易坚持，适合在家或健身房安全减脂培养习惯享受健康生活！",
        "有没有明明吃得很少却总感觉肚子胀得难受？熬夜加班后第二天脸色蜡黄得像生病？这些问题都在提醒你需要调整生活习惯啦。每天睡前双手搓热顺时针揉腹五分钟，就像给身体做温柔的唤醒操。特别推荐的苹果枸杞饮：苹果切块加去核红枣，配上莲子芯小火慢炖20分钟，清甜滋润好吸收。鲜陈皮炖牛肉更是经典组合，既能补充营养又能帮助消化。坚持两周你会发现早起时的轻盈感，镜子里的气色明显透亮，整个消化系统都变得规律顺畅。记得平时多用保温杯装温水，给身体持续温暖的呵护。",
        "为什么你越减肥越容易暴食反弹？很多姐妹饿到头昏手抖还在硬扛。过度节食会让代谢下降三到四成，这才是体重反复的关键。科学数据显示，允许合理加餐的减脂组三个月平均多瘦5%体脂。当你出现明显饥饿感时，马上吃20克蛋白质加100克蔬菜，比如一个水煮蛋配上西蓝花，这样既能稳住血糖又能保持代谢活力。记住，真正有效的减脂要让身体处于舒适状态，聪明的进食不是放纵，而是保持代谢燃烧的必备策略。",
        "体重掉了20斤照镜子却还是圆肩厚背粗腿？这不是你的错觉。深层筋膜粘连让脂肪分布不均才是元凶，记住这三个黄金动作。第一步大腿前侧弓步拉伸保持骨盆中立，第二步坐姿前屈配合呼吸下压，第三步泡沫轴滚动重点放松跟腱区。运动后立即进行能松解深层筋膜，让被脂肪包裹的肌肉恢复原有长度。连续两周早晚各做一次，你会发现皮肤逐渐紧致出线条，牛仔裤都能穿出腿型变化。建议搭配清晨空腹照镜观察，视觉反馈会让你更有动力坚持科学塑形。真正的体型管理不是饿瘦数字，而是让每斤肉都长在该长的位置。",
        "当工作压得喘不过气，撕零食包装的手为啥停不下来？这些让我们瞬间快乐的食物，其实在和身体进行着精密对话！（钩子）辣椒里的秘密成分能激活身体的快乐开关，刺激释放天然止痛剂。香蕉经过代谢会变成调节情绪的血清素，蛋黄里的关键营养素更是神经传递的加速器。（核心）重点来了！上午压力大选微辣坚果，下午情绪低谷喝香蕉奶昔，晚上焦虑试试鸡蛋沙拉搭配。这些藏在日常饮食里的快乐密码，正在被现代营养学重新定义！（深化）",
        "你是不是早起第一口就吃包子馒头？精制碳水让血糖坐过山车，身体自动开启囤脂模式。今天教你营养师私藏的黄金早餐公式，吃饱不饿轻松掉秤。用玉米荞麦面代替精米白面，实测血糖波动降42%，搭配蒜香生菜煎蛋，橄榄油爆香蒜末记得加五勺清水稀释。关键秘诀是蔬菜打底再煎蛋，最后淋汁锁住9成营养。这套组合拳同样适合午晚餐，记住先吃200克绿叶菜，优质蛋白和低GI碳水按2:1配比。跟着这个顺序吃，让身体24小时处于燃脂模式。"
       ]
    
    # 开始批量测试
    total_count = len(test_texts)
    
    # 线程安全的计数器
    success_count = [0]  # 使用列表以便在线程间共享
    fail_count = [0]
    total_time = [0.0]
    completed_count = [0]  # 已完成数量
    
    # 文件写入锁
    file_lock = threading.Lock()
    
    print(f"\n【开始批量测试】")
    print(f"总共 {total_count} 条测试文本")
    print(f"开始时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 60)
    
    # 记录开始时间
    start_time = time.time()
    
    # 打开文件准备写入
    with open(output_filename, 'w', encoding='utf-8') as f:
        # 写入文件头
        f.write("=" * 80 + "\n")
        f.write("RAG合规检测系统 - 合规检测批量测试结果（并发版）\n")
        f.write("=" * 80 + "\n")
        f.write(f"测试接口: /api/v1/compliance/check\n")
        f.write(f"测试时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"测试总数: {total_count}\n")
        f.write(f"并发线程数: {max_workers}\n")
        f.write("=" * 80 + "\n\n")
        f.flush()
        
        # 线程安全的测试函数
        def test_single(idx: int, text: str):
            """单个测试任务"""
            print(f"[{idx}/{total_count}] 正在测试...", end=" ", flush=True)
            
            # 执行测试（使用合规检测接口）
            result = tester.test_compliance_check(text)
            
            # 统计结果（线程安全）
            response_time = result.get('response_time', 0)
            with file_lock:
                if result.get('status_code') == 200:
                    success_count[0] += 1
                    status = "✅"
                else:
                    fail_count[0] += 1
                    status = "❌"
                
                total_time[0] += response_time
                completed_count[0] += 1
                
                # 格式化并写入结果
                formatted_result = format_result(idx, text, result)
                f.write(formatted_result)
                f.flush()  # 实时刷新到文件
            
            print(f"{status} 耗时: {response_time:.2f}秒")
            return idx, result
        
        # 使用线程池并发执行
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交所有任务
            future_to_idx = {
                executor.submit(test_single, idx, text): idx 
                for idx, text in enumerate(test_texts, 1)
            }
            
            # 等待所有任务完成（可选，用于获取结果）
            for future in as_completed(future_to_idx):
                try:
                    future.result()
                except Exception as e:
                    idx = future_to_idx[future]
                    print(f"\n测试 #{idx} 发生异常: {e}")
        
        # 写入统计信息
        elapsed_time = time.time() - start_time
        f.write("\n" + "=" * 80 + "\n")
        f.write("测试统计\n")
        f.write("=" * 80 + "\n")
        f.write(f"总测试数: {total_count}\n")
        f.write(f"成功: {success_count[0]}\n")
        f.write(f"失败: {fail_count[0]}\n")
        f.write(f"成功率: {(success_count[0]/total_count*100):.2f}%\n")
        f.write(f"总响应时间: {total_time[0]:.2f}秒\n")
        f.write(f"平均响应时间: {(total_time[0]/total_count):.2f}秒\n")
        f.write(f"实际总耗时: {elapsed_time:.2f}秒\n")
        f.write(f"并发加速比: {(total_time[0]/elapsed_time):.2f}x\n")
        f.write(f"结束时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # 打印最终统计
    print("\n" + "=" * 60)
    print("【测试完成】")
    print("=" * 60)
    print(f"总测试数: {total_count}")
    print(f"成功: {success_count[0]} ✅")
    print(f"失败: {fail_count[0]} ❌")
    print(f"成功率: {(success_count[0]/total_count*100):.2f}%")
    print(f"总响应时间: {total_time[0]:.2f}秒")
    print(f"平均响应时间: {(total_time[0]/total_count):.2f}秒")
    print(f"实际总耗时: {elapsed_time:.2f}秒")
    print(f"并发加速比: {(total_time[0]/elapsed_time):.2f}x")
    print(f"\n结果已保存到: {output_filename}")


if __name__ == "__main__":
    main()
