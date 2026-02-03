async function main(args) {
    // ⭐ 师父版架构：Coze只负责触发，Python负责一切
    // 参数接收（超级兼容版）
    const inputData = args.read_rows_output || args.video_data_json || {};
    const startRow = parseInt(args.start_row || 2);
    let serviceUrl = args.service_url || "http://localhost:8000";
    const spreadsheetToken = args.spreadsheet_token || "";
    const sheetId = args.sheet_id || "";

    // URL 修复
    if (!serviceUrl.startsWith("http")) serviceUrl = "http://" + serviceUrl;
    if (serviceUrl.endsWith("/")) serviceUrl = serviceUrl.slice(0, -1);

    // 解析数据
    let videoList = [];
    if (typeof inputData === 'string') {
        try { videoList = JSON.parse(inputData); } catch (e) { }
    } else if (inputData.valueRange && inputData.valueRange.valuesJsonString) {
        try { videoList = JSON.parse(inputData.valueRange.valuesJsonString); } catch (e) { }
    } else if (inputData.data && inputData.data.valueRange && inputData.data.valueRange.valuesJsonString) {
        try { videoList = JSON.parse(inputData.data.valueRange.valuesJsonString); } catch (e) { }
    } else if (inputData.valuesJsonString) {
        try { videoList = JSON.parse(inputData.valuesJsonString); } catch (e) { }
    } else if (Array.isArray(inputData.values)) {
        videoList = inputData.values;
    }

    const results = [];

    // 异步触发批处理
    for (let i = 0; i < videoList.length; i++) {
        const rowIndex = startRow + i;
        const firstCell = videoList[i] ? videoList[i][0] : null;

        let videoUrl = "";
        if (typeof firstCell === 'string') videoUrl = firstCell;
        else if (firstCell && firstCell.link) videoUrl = firstCell.link;
        else if (Array.isArray(firstCell) && firstCell[0] && firstCell[0].link) videoUrl = firstCell[0].link;

        if (!videoUrl) continue;

        // 这里我们只需要触发请求，甚至不需要等待结果（如果想要纯异步的话）
        // 但为了能在 Coze 里看到进度，我们还是 await，但是 Python 端已经负责了写回
        try {
            const res = await fetch(serviceUrl + "/process_video", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    video_url: videoUrl,
                    row_index: rowIndex,
                    spreadsheet_token: spreadsheetToken, // 传递给 Python
                    sheet_id: sheetId                    // 传递给 Python
                })
            });

            if (res.ok) {
                const data = await res.json();
                results.push({ row: rowIndex, status: data.status, msg: "已触发处理" });
            } else {
                results.push({ row: rowIndex, status: "error", msg: "HTTP " + res.status });
            }
        } catch (e) {
            results.push({ row: rowIndex, status: "error", msg: e.message });
        }
    }

    return {
        count: results.length,
        details: results
    };
}
