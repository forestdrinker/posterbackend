import lark_oapi as lark
from lark_oapi.api.sheets.v3 import *
from config import config
from utils.logger import setup_logger

logger = setup_logger("feishu_client")

class FeishuClient:
    def __init__(self):
        self.app_id = config.LARK_APP_ID
        self.app_secret = config.LARK_APP_SECRET
        
        if not self.app_id or not self.app_secret:
            logger.warning("未配置 LARK_APP_ID 或 LARK_APP_SECRET，飞书写回功能将无法使用")
            self.client = None
        else:
            self.client = lark.Client.builder() \
                .app_id(self.app_id) \
                .app_secret(self.app_secret) \
                .log_level(lark.LogLevel.INFO) \
                .build()

    def write_cell(self, spreadsheet_token, sheet_id, row_index, text, check_result):
        """
        向飞书表格指定行写入文案和质检结果
        :param row_index: 行号（2开始）
        :param text: 仿写文案 (C列)
        :param check_result: 质检结果 (D列)
        """
        if not self.client:
            logger.error("FeishuClient 未初始化，无法写入")
            return False

        # 构造 Range: C{row}:D{row}
        # 这里的 range 格式通常是 "sheetId!C2:D2" 或者如果不指定 sheetId 默认可能是第一个表，但最好指定
        # 如果 sheet_id 为空或 "0"，可能需要尝试只传 range 或者获取 sheet 信息
        # 根据 Coze 经验，Range 可以包含 sheetId
        
        range_str = f"{sheet_id}!C{row_index}:D{row_index}" if sheet_id else f"C{row_index}:D{row_index}"
        
        # 构造请求数据
        values = [[text, check_result]]
        
        request = WriteDataSpreadsheetRequest.builder() \
            .spreadsheet_token(spreadsheet_token) \
            .request_body(WriteDataSpreadsheetRequestBody.builder() \
                .value_range(ValueRange.builder() \
                    .range(range_str) \
                    .values(values) \
                    .build()) \
                .build()) \
            .build()

        response = self.client.sheets.v3.spreadsheet.write_data(request)

        if not response.success():
            logger.error(f"写入飞书表格失败: code={response.code}, msg={response.msg}, log_id={response.get_log_id()}")
            return False
            
        logger.info(f"成功写入飞书表格: row={row_index}")
        return True

feishu_client = FeishuClient()
