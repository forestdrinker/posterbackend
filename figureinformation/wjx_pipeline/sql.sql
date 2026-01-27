CREATE TABLE IF NOT EXISTS wjx_audit_records_v2 (
    id BIGINT PRIMARY KEY AUTO_INCREMENT COMMENT '自增主键',

    -- 问卷星关联
    questionnaire_id VARCHAR(64) NOT NULL COMMENT '问卷ID',
    answer_id VARCHAR(64) NOT NULL COMMENT '答卷ID（业务唯一键）',

    -- 基础标签
    name VARCHAR(50) NULL COMMENT '姓名',
    title VARCHAR(16) NULL COMMENT '个人title（建议≤8字）',

    -- 照片（两张）
    half_body_img_path VARCHAR(512) NULL COMMENT '半身定妆照路径',
    full_body_img_path VARCHAR(512) NULL COMMENT '全身定妆照路径',

    -- 声音素材
    raw_media_path VARCHAR(512) NULL COMMENT '原始音频/视频文件路径（mp4/wav/mp3等）',
    mp3_path VARCHAR(512) NULL COMMENT '转换后MP3路径',
    raw_filename VARCHAR(255) NULL COMMENT '原始文件名（仅文件名，便于展示）',

    -- 审核
    audit_status VARCHAR(20) NOT NULL DEFAULT '待审核' COMMENT '审核状态：待审核/待补充/通过/驳回等',
    audit_remark VARCHAR(500) NULL COMMENT '审核备注/驳回说明',
    reject_reason VARCHAR(200) NULL COMMENT '结构化驳回原因（可选）',

    -- 归档
    archived_status ENUM('未归档','已归档') NOT NULL DEFAULT '未归档' COMMENT '是否已归档',
    archived_at TIMESTAMP NULL COMMENT '归档时间',

    -- 时间戳wjx_audit_records_v2wjx_audit_recordswjx_audit_recordsmp3_pathaudit_status
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',

    -- 约束：同一答卷只允许一条
    UNIQUE KEY uk_answer_id (answer_id),

    -- 常用查询索引（可选但推荐）
    KEY idx_audit_status (audit_status),
    KEY idx_questionnaire (questionnaire_id),
    KEY idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='问卷星数字人采集-审核与归档记录表';
