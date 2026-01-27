"""
测试脚本：验证数据库连接和幂等写入
"""
import sys
from pathlib import Path

# 添加 modules 到路径
sys.path.insert(0, str(Path(__file__).parent / 'modules'))

from modules.database import Database
from modules.utils import Config, setup_logger

logger = setup_logger('test_db')


def test_connection():
    """测试数据库连接"""
    print("\n" + "=" * 60)
    print("测试 1: 数据库连接")
    print("=" * 60)
    
    try:
        db = Database()
        if db.test_connection():
            print("✅ 数据库连接成功")
            return True
        else:
            print("❌ 数据库连接失败")
            return False
    except Exception as e:
        print(f"❌ 连接错误: {e}")
        return False


def test_upsert():
    """测试幂等写入"""
    print("\n" + "=" * 60)
    print("测试 2: 幂等写入")
    print("=" * 60)
    
    try:
        db = Database()
        
        # 准备测试数据
        test_record = {
            'survey_id': 'test_survey_001',
            'answer_id': 'test_answer_001',
            'name': '张三',
            'title': '测试标题',
            'mp3_path': '/test/path/test.mp3',
            'audit_status': '待审核'
        }
        
        # 第一次写入
        print("\n▶ 第一次写入（新增）")
        db.upsert_record(test_record)
        print("✅ 写入成功")
        
        # 模拟人工审核
        print("\n▶ 模拟人工审核：设置 audit_status = '通过'")
        with db.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "UPDATE wjx_audit_records_v2 SET audit_status = '通过', audit_remark = '测试通过' WHERE answer_id = %s",
                    ('test_answer_001',)
                )
        print("✅ 审核状态已更新")
        
        # 第二次写入（修改 name，但不应覆盖 audit_status）
        print("\n▶ 第二次写入（更新，应保留审核状态）")
        test_record['name'] = '李四'
        db.upsert_record(test_record)
        print("✅ 更新成功")
        
        # 验证结果
        print("\n▶ 验证结果")
        with db.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT name, audit_status, audit_remark FROM wjx_audit_records_v2 WHERE answer_id = %s",
                    ('test_answer_001',)
                )
                result = cursor.fetchone()
        
        if result:
            print(f"  姓名: {result['name']} (预期: 李四)")
            print(f"  审核状态: {result['audit_status']} (预期: 通过)")
            print(f"  审核备注: {result['audit_remark']} (预期: 测试通过)")
            
            if result['name'] == '李四' and result['audit_status'] == '通过':
                print("\n✅ 幂等写入测试通过：姓名已更新，审核状态保留")
                return True
            else:
                print("\n❌ 幂等写入测试失败")
                return False
        else:
            print("\n❌ 未找到测试数据")
            return False
            
    except Exception as e:
        print(f"\n❌ 测试错误: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_archive_query():
    """测试归档查询"""
    print("\n" + "=" * 60)
    print("测试 3: 归档查询")
    print("=" * 60)
    
    try:
        db = Database()
        records = db.get_records_for_archive()
        print(f"✅ 查询成功，找到 {len(records)} 条待归档记录")
        
        if records:
            print("\n待归档记录示例:")
            for i, record in enumerate(records[:3], 1):
                print(f"  {i}. answer_id: {record['answer_id']}, status: {record['audit_status']}")
        
        return True
    except Exception as e:
        print(f"❌ 查询错误: {e}")
        return False


def cleanup_test_data():
    """清理测试数据"""
    print("\n" + "=" * 60)
    print("清理测试数据")
    print("=" * 60)
    
    try:
        db = Database()
        with db.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("DELETE FROM wjx_audit_records_v2 WHERE answer_id LIKE 'test_%'")
                deleted = cursor.rowcount
        
        print(f"✅ 已清理 {deleted} 条测试数据")
        return True
    except Exception as e:
        print(f"❌ 清理错误: {e}")
        return False


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("问卷星系统 - 数据库测试工具")
    print("=" * 60)
    
    # 测试配置
    try:
        config = Config()
        config.validate()
        print("✅ 配置验证通过")
    except Exception as e:
        print(f"❌ 配置错误: {e}")
        print("\n请检查 config.env 文件中的数据库配置")
        return
    
    # 运行测试
    results = []
    
    results.append(("数据库连接", test_connection()))
    
    if results[0][1]:  # 如果连接成功
        results.append(("幂等写入", test_upsert()))
        results.append(("归档查询", test_archive_query()))
        
        # 询问是否清理
        print("\n" + "=" * 60)
        response = input("是否清理测试数据？(y/n): ").strip().lower()
        if response == 'y':
            cleanup_test_data()
    
    # 总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    
    for test_name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{test_name}: {status}")
    
    all_passed = all(result[1] for result in results)
    
    if all_passed:
        print("\n🎉 所有测试通过！系统可以正常使用。")
    else:
        print("\n⚠️ 部分测试失败，请检查配置和数据库连接。")


if __name__ == '__main__':
    main()
