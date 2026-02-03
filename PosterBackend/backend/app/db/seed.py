"""
Seed data script - inserts test data into the database.
Run with: python -m app.db.seed
"""
from app.database import SessionLocal, init_db
from app.models import Customer, User, Material, Template, SystemConfig, MaterialType, MaterialScope


def seed_customers(db):
    """Create test customers."""
    customers = [
        Customer(
            name="东方红",
            code="dfh",
            description="东方红健康管理品牌",
            logo_url="https://example.com/dfh-logo.png",
            is_active=True
        ),
        Customer(
            name="三头六臂",
            code="stlb",
            description="三头六臂AI赋能平台",
            logo_url="https://example.com/stlb-logo.png",
            is_active=True
        ),
    ]
    
    for customer in customers:
        existing = db.query(Customer).filter(Customer.code == customer.code).first()
        if not existing:
            db.add(customer)
            print(f"  ✅ Created customer: {customer.name}")
        else:
            print(f"  ⏭️ Customer exists: {customer.name}")
    
    db.commit()
    return db.query(Customer).all()


def seed_users(db, customers):
    """Create test users for each customer."""
    dfh = next((c for c in customers if c.code == "dfh"), None)
    stlb = next((c for c in customers if c.code == "stlb"), None)
    
    users_data = []
    
    if dfh:
        users_data.extend([
            User(
                customer_id=dfh.id,
                username="zhangsan",
                nickname="张三",
                phone="13800138001",
                qrcode_url="https://example.com/qr/zhangsan.png",
                signature="健康生活，从我做起"
            ),
            User(
                customer_id=dfh.id,
                username="lisi",
                nickname="李四",
                phone="13800138002",
                qrcode_url="https://example.com/qr/lisi.png",
                signature="专注健康管理20年"
            ),
        ])
    
    if stlb:
        users_data.extend([
            User(
                customer_id=stlb.id,
                username="wangwu",
                nickname="王五",
                phone="13800138003",
                qrcode_url="https://example.com/qr/wangwu.png",
                signature="AI赋能，让营销更简单"
            ),
        ])
    
    for user in users_data:
        existing = db.query(User).filter(
            User.customer_id == user.customer_id,
            User.username == user.username
        ).first()
        if not existing:
            db.add(user)
            print(f"  ✅ Created user: {user.nickname}")
        else:
            print(f"  ⏭️ User exists: {user.nickname}")
    
    db.commit()
    return db.query(User).all()


def seed_materials(db, customers):
    """Create test materials."""
    dfh = next((c for c in customers if c.code == "dfh"), None)
    
    if not dfh:
        return []
    
    materials_data = [
        Material(
            customer_id=dfh.id,
            name="东方红Logo",
            type=MaterialType.LOGO,
            scope=MaterialScope.COMMON,
            file_url="https://example.com/materials/dfh-logo.png",
            description="东方红品牌官方Logo"
        ),
        Material(
            customer_id=dfh.id,
            name="健康案例1",
            type=MaterialType.CASE,
            scope=MaterialScope.COMMON,
            file_url="https://example.com/materials/case1.jpg",
            tags="健康,案例,成功故事",
            description="客户成功案例展示"
        ),
        Material(
            customer_id=dfh.id,
            name="每日健康文案",
            type=MaterialType.COPYWRITING,
            scope=MaterialScope.COMMON,
            content="健康是人生最大的财富，让我们一起守护健康！",
            tags="健康,每日,文案"
        ),
    ]
    
    for material in materials_data:
        existing = db.query(Material).filter(
            Material.customer_id == material.customer_id,
            Material.name == material.name
        ).first()
        if not existing:
            db.add(material)
            print(f"  ✅ Created material: {material.name}")
        else:
            print(f"  ⏭️ Material exists: {material.name}")
    
    db.commit()
    return db.query(Material).all()


def seed_templates(db, customers):
    """Create test templates."""
    dfh = next((c for c in customers if c.code == "dfh"), None)
    
    if not dfh:
        return []
    
    templates_data = [
        Template(
            customer_id=dfh.id,
            name="健康海报模板",
            code="health_poster",
            description="用于生成健康主题的宣传海报",
            prompt_template="生成一张关于{topic}的健康宣传海报，风格{style}",
            workflow_id="7597770967998251059",
            preview_url="https://example.com/templates/health_poster_preview.png"
        ),
        Template(
            customer_id=dfh.id,
            name="产品推广模板",
            code="product_promo",
            description="用于生成产品推广素材",
            prompt_template="为产品{product}生成推广海报，突出{features}",
            preview_url="https://example.com/templates/product_promo_preview.png"
        ),
    ]
    
    for template in templates_data:
        existing = db.query(Template).filter(
            Template.customer_id == template.customer_id,
            Template.code == template.code
        ).first()
        if not existing:
            db.add(template)
            print(f"  ✅ Created template: {template.name}")
        else:
            print(f"  ⏭️ Template exists: {template.name}")
    
    db.commit()
    return db.query(Template).all()


def seed_configs(db):
    """Create system configurations."""
    configs_data = [
        SystemConfig(
            key="COZE_API_TOKEN",
            value="",  # Leave empty, set via .env
            description="Coze API Token",
            is_secret=True,
            group="coze"
        ),
        SystemConfig(
            key="BANANA_API_KEY",
            value="",
            description="Banana API Key",
            is_secret=True,
            group="banana"
        ),
        SystemConfig(
            key="DEFAULT_WORKFLOW_ID",
            value="7597770967998251059",
            description="默认Coze工作流ID",
            is_secret=False,
            group="coze"
        ),
    ]
    
    for config in configs_data:
        existing = db.query(SystemConfig).filter(SystemConfig.key == config.key).first()
        if not existing:
            db.add(config)
            print(f"  ✅ Created config: {config.key}")
        else:
            print(f"  ⏭️ Config exists: {config.key}")
    
    db.commit()


def run_seed():
    """Run all seed functions."""
    print("\n🌱 Starting database seeding...\n")
    
    # Ensure tables exist
    print("📦 Initializing database tables...")
    init_db()
    print("  ✅ Tables ready\n")
    
    db = SessionLocal()
    try:
        print("👥 Seeding customers...")
        customers = seed_customers(db)
        
        print("\n👤 Seeding users...")
        seed_users(db, customers)
        
        print("\n📦 Seeding materials...")
        seed_materials(db, customers)
        
        print("\n📄 Seeding templates...")
        seed_templates(db, customers)
        
        print("\n⚙️ Seeding system configs...")
        seed_configs(db)
        
        print("\n✅ Seeding completed successfully!\n")
        
    except Exception as e:
        print(f"\n❌ Seeding failed: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
