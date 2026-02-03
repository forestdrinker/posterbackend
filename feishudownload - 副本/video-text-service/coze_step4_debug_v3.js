async function main(args) {
    // ⭐ 终极修复：同时检查两个可能的参数名
    const inputData = args.read_rows_output || args.video_data_json || {};

    const startRow = parseInt(args.start_row || 2);
    let serviceUrl = args.service_url || "http://localhost:8000";

    // URL 修复
    if (!serviceUrl.startsWith("http")) serviceUrl = "http://" + serviceUrl;
    if (serviceUrl.endsWith("/")) serviceUrl = serviceUrl.slice(0, -1);

    const debugLogs = [];
    function log(msg) { debugLogs.push(msg); }

    log("=== 参数名检查 ===");
    // 打印所有传入的参数名，看看到底传了啥
    log(`Args Keys: ${Object.keys(args).join(", ")}`);

    let readRowsData = inputData;
    log(`选中数据类型: ${typeof readRowsData}`);

    if (typeof readRowsData === 'string') {
        try { readRowsData = JSON.parse(readRowsData); log("解析String成功"); }
        catch (e) { }
    }

    // 打印数据内部 Keys
    try { log(`Data Keys: ${Object.keys(readRowsData).join(", ")}`); }
    catch (e) { }

    let videoList = [];

    // 🔍 查找数据
    if (readRowsData.valueRange && readRowsData.valueRange.valuesJsonString) {
        log("✅ 路径1: root.valueRange");
        try { videoList = JSON.parse(readRowsData.valueRange.valuesJsonString); } catch (e) { }
    } else if (readRowsData.data && readRowsData.data.valueRange && readRowsData.data.valueRange.valuesJsonString) {
        log("✅ 路径2: root.data.valueRange");
        try { videoList = JSON.parse(readRowsData.data.valueRange.valuesJsonString); } catch (e) { }
    } else if (readRowsData.valuesJsonString) {
        log("✅ 路径3: root.valuesJsonString");
        try { videoList = JSON.parse(readRowsData.valuesJsonString); } catch (e) { }
    } else if (Array.isArray(readRowsData.values)) {
        log("✅ 路径4: root.values");
        videoList = readRowsData.values;
    } else {
        log("❌ 未找到数据");
    }

    log(`行数: ${videoList.length}`);

    if (videoList.length === 0) {
        return { results: [{ row: 0, text: "调试失败", check: debugLogs.join(" | ") }] };
    }

    // ... 正常处理逻辑 ...
    const results = [];
    for (let i = 0; i < videoList.length; i++) {
        const rowIndex = startRow + i;
        const firstCell = videoList[i] ? videoList[i][0] : null;

        let videoUrl = "";
        if (typeof firstCell === 'string') videoUrl = firstCell;
        else if (firstCell && firstCell.link) videoUrl = firstCell.link;
        else if (Array.isArray(firstCell) && firstCell[0] && firstCell[0].link) videoUrl = firstCell[0].link;

        if (serviceUrl.includes("localhost")) {
            if (videoUrl) results.push({ row: rowIndex, text: `【模拟】URL: ${videoUrl.substring(0, 10)}...`, check: "pass" });
            else results.push({ row: rowIndex, text: "无URL (模拟)", check: "skip" });
            continue;
        }

        if (!videoUrl) {
            results.push({ row: rowIndex, text: "无URL", check: "skip" });
            continue;
        }

        try {
            const res = await fetch(serviceUrl + "/process_video", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ video_url: videoUrl, row_index: rowIndex })
            });
            if (!res.ok) throw new Error("HTTP " + res.status);
            const data = await res.json();
            if (data.status === "success") {
                results.push({ row: rowIndex, text: data.data.rewritten_text, check: data.data.check_result });
            } else {
                results.push({ row: rowIndex, text: "错误: " + data.error_message, check: "error" });
            }
        } catch (e) {
            results.push({ row: rowIndex, text: "请求失败: " + e.message, check: "error" });
        }
    }

    return { results: results };
}
