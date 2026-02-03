async function main(args) {
    let readRowsData = args.read_rows_output || {};
    const startRow = parseInt(args.start_row || 2);
    let serviceUrl = args.service_url || "http://localhost:8000";

    // URL 修复
    if (!serviceUrl.startsWith("http")) serviceUrl = "http://" + serviceUrl;
    if (serviceUrl.endsWith("/")) serviceUrl = serviceUrl.slice(0, -1);

    // ⭐ 调试日志收集器
    const debugLogs = [];
    function log(msg) {
        console.log(msg);
        debugLogs.push(msg); // 同时也存到数组里
    }

    log(`[Start] 输入类型: ${typeof readRowsData}`);

    if (typeof readRowsData === 'string') {
        log("输入是字符串，尝试解析...");
        try {
            readRowsData = JSON.parse(readRowsData);
            log("解析成功");
        } catch (e) {
            log("解析失败: " + e.message);
        }
    }

    const keys = Object.keys(readRowsData);
    log(`keys: ${keys.join(", ")}`);

    let videoList = [];

    // 🔍 查找数据
    if (readRowsData.valueRange && readRowsData.valueRange.valuesJsonString) {
        log("✅ 路径 1: root.valueRange");
        try {
            videoList = JSON.parse(readRowsData.valueRange.valuesJsonString);
        } catch (e) { log("路径1解析JSON失败"); }
    } else if (readRowsData.data && readRowsData.data.valueRange && readRowsData.data.valueRange.valuesJsonString) {
        log("✅ 路径 2: root.data.valueRange");
        try {
            videoList = JSON.parse(readRowsData.data.valueRange.valuesJsonString);
        } catch (e) { log("路径2解析JSON失败"); }
    } else if (readRowsData.valuesJsonString) {
        log("✅ 路径 3: root.valuesJsonString");
        try {
            videoList = JSON.parse(readRowsData.valuesJsonString);
        } catch (e) { log("路径3解析JSON失败"); }
    } else if (Array.isArray(readRowsData.values)) {
        log("✅ 路径 4: root.values (Array)");
        videoList = readRowsData.values;
    } else {
        log("❌ 未找到任何数据路径");
    }

    log(`提取行数: ${videoList.length}`);

    const results = [];

    // 如果没有数据，返回调试信息作为结果
    if (videoList.length === 0) {
        results.push({
            row: 0,
            text: "【调试模式】未找到数据",
            check: debugLogs.join(" | ")
        });
        return { results: results };
    }

    for (let i = 0; i < videoList.length; i++) {
        const rowIndex = startRow + i;
        const firstCell = videoList[i] ? videoList[i][0] : null;

        let videoUrl = "";
        if (typeof firstCell === 'string') {
            videoUrl = firstCell;
        } else if (firstCell && firstCell.link) {
            videoUrl = firstCell.link;
        } else if (Array.isArray(firstCell) && firstCell[0] && firstCell[0].link) {
            videoUrl = firstCell[0].link;
        }

        // 模拟 localhost
        if (serviceUrl.includes("localhost")) {
            if (videoUrl) {
                results.push({
                    row: rowIndex,
                    text: `【模拟】URL: ${videoUrl.substring(0, 15)}...`,
                    check: "pass"
                });
            } else {
                results.push({ row: rowIndex, text: "无URL", check: "skip" });
            }
            continue;
        }

        // ... (省略真实请求逻辑，反正目前卡在前面)
        if (videoUrl) {
            results.push({ row: rowIndex, text: "WaitRealReq", check: "pending" });
        }
    }

    // 如果没有生成任何结果（比如都是空URL），也返回调试日志
    if (results.length === 0) {
        results.push({
            row: 0,
            text: "【调试模式】有数据但无结果",
            check: debugLogs.join(" | ")
        });
    }

    return { results: results };
}
