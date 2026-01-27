-- ========================================
-- 问卷星音视频审核数据表（v2版本）
-- 数据库: along_test
-- ========================================

CREATE TABLE IF NOT EXISTS `wjx_audit_records_v2` (
  `id` INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
  
  -- 基础标识
  `survey_id` VARCHAR(100) NOT NULL COMMENT '问卷ID',
  `answer_id` VARCHAR(100) NOT NULL UNIQUE COMMENT '答卷ID（唯一约束）',
  
  -- 照片路径
  `half_body_photo_path` VARCHAR(500) DEFAULT NULL COMMENT '半身照路径',
  `full_body_photo_path` VARCHAR(500) DEFAULT NULL COMMENT '全身照路径',
  
  -- 音视频路径
  `original_media_path` VARCHAR(500) DEFAULT NULL COMMENT '原始音视频路径',
  `mp3_path` VARCHAR(500) DEFAULT NULL COMMENT '转换后MP3路径',
  
  -- 用户信息
  `name` VARCHAR(100) DEFAULT NULL COMMENT '姓名',
  `title` VARCHAR(8) DEFAULT NULL COMMENT '标题（≤8字）',
  
  -- 审核信息
  `audit_status` VARCHAR(20) DEFAULT '待审核' COMMENT '审核状态：待审核/通过/驳回',
  `audit_remark` TEXT DEFAULT NULL COMMENT '审核备注',
  
  -- 归档信息
  `archived_status` VARCHAR(20) DEFAULT '未归档' COMMENT '归档状态：未归档/已归档',
  `archived_at` DATETIME DEFAULT NULL COMMENT '归档时间',
  
  -- 时间戳
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  
  -- 索引
  KEY `idx_survey_id` (`survey_id`),
  KEY `idx_audit_status` (`audit_status`),
  KEY `idx_archived_status` (`archived_status`),
  KEY `idx_created_at` (`created_at`)
  
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='问卷星音视频审核记录表v2';

-- ========================================
-- 说明
-- ========================================
-- 1. answer_id 唯一约束：支持幂等写入
-- 2. audit_status 控制审核流程：
--    - 待审核：初始状态
--    - 通过：归档到 pass 目录
--    - 驳回：归档到 reject 目录
-- 3. archived_status 防止重复归档
-- 4. 系统不会覆盖已填写的 audit_status 和 audit_remark
