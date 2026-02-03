async function main(args) {
    // ⭐ 修复：使用 let 而不是 const，允许重新赋值
    let readRowsData = args.read_rows_output || {};
    const startRow = parseInt(args.start_row || 2);
    let serviceUrl = args.service_url || "http://localhost:8000";

    // URL 修复逻辑
    if (!serviceUrl.startsWith("http")) serviceUrl = "http://" + serviceUrl;
    if (serviceUrl.endsWith("/")) serviceUrl = serviceUrl.slice(0, -1);

    console.log("=== 超级调试模式 v2 ===");
    console.log("输入类型:", typeof readRowsData);

    // 如果是字符串，尝试解析
    if (typeof readRowsData === 'string') {
        console.log("⚠️ 输入是字符串，尝试解析...");
        try { readRowsData = JSON.parse(readRowsData); } catch (e) { }
    }

    console.log("Keys:", Object.keys(readRowsData));

    // 🔍 暴力查找 valuesJsonString
    let valuesJsonString = "";

    if (readRowsData.valueRange && readRowsData.valueRange.valuesJsonString) {
        console.log("✅ 路径 1: root.valueRange");
        valuesJsonString = readRowsData.valueRange.valuesJsonString;
    } else if (readRowsData.data && readRowsData.data.valueRange && readRowsData.data.valueRange.valuesJsonString) {
        console.log("✅ 路径 2: root.data.valueRange");
        valuesJsonString = readRowsData.data.valueRange.valuesJsonString;
    } else if (readRowsData.valuesJsonString) {
        console.log("✅ 路径 3: root.valuesJsonString");
        valuesJsonString = readRowsData.valuesJsonString;
    }

    let videoList = [];

    // 解析数据
    if (valuesJsonString) {
        try {
            videoList = JSON.parse(valuesJsonString);
            console.log("成功解析 valuesJsonString, 行数:", videoList.length);
        } catch (e) {
            console.log("❌ 解析 valuesJsonString 失败:", e.message);
        }
    } else if (readRowsData.values) {
        console.log("✅ 路径 4: root.values (Array)");
        videoList = readRowsData.values;
    } else if (readRowsData.data && readRowsData.data.values) {
        console.log("✅ 路径 5: root.data.values (Array)");
        videoList = readRowsData.data.values;
    } else {
        console.log("❌ 严重: 没找到任何视频数据！");
    }

    const results = [];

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

        console.log(`行 ${rowIndex} URL: ${videoUrl || "空"}`);

        // 模拟 localhost
        if (serviceUrl.includes("localhost")) {
            if (videoUrl) {
                results.push({
                    row: rowIndex,
                    text: `【模拟】已获取URL: ${videoUrl.substring(0, 20)}...`,
                    check: "pass"
                });
            } else {
                results.push({ row: rowIndex, text: "无URL", check: "skip" });
            }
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

    console.log("最终结果数:", results.length);
    return { results: results };
}
