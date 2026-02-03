async function main(args) {
    const readRowsData = args.read_rows_output || {};
    const startRow = parseInt(args.start_row || 2);
    let serviceUrl = args.service_url || "";

    console.log("=== 调试信息 ===");
    console.log("原始服务地址:", serviceUrl);

    // 强制修正 URL
    if (!serviceUrl) {
        // 如果为空，给一个默认值方便调试，或者抛出错误
        console.log("⚠️ 警告：service_url 为空！使用默认 http://localhost:8000");
        serviceUrl = "http://localhost:8000";
    }

    if (!serviceUrl.startsWith("http://") && !serviceUrl.startsWith("https://")) {
        console.log("⚠️ 警告：URL 缺少协议前缀，自动补充 http://");
        serviceUrl = "http://" + serviceUrl;
    }

    // 移除末尾斜杠
    if (serviceUrl.endsWith("/")) {
        serviceUrl = serviceUrl.slice(0, -1);
    }

    console.log("最终服务地址:", serviceUrl);
    console.log("Data keys:", Object.keys(readRowsData));

    let videoList = [];

    // 解析数据
    if (readRowsData.valueRange && readRowsData.valueRange.valuesJsonString) {
        console.log(">>> 模式 A: valueRange found");
        videoList = JSON.parse(readRowsData.valueRange.valuesJsonString);
    } else if (readRowsData.values) {
        videoList = readRowsData.values;
    }

    console.log("数据行数:", videoList.length);

    const results = [];

    for (let i = 0; i < videoList.length; i++) {
        const rowIndex = startRow + i;
        const firstCell = videoList[i][0];

        let videoUrl = "";
        if (typeof firstCell === 'string') {
            videoUrl = firstCell;
        } else if (firstCell && firstCell.link) {
            videoUrl = firstCell.link;
        } else if (Array.isArray(firstCell) && firstCell[0] && firstCell[0].link) {
            videoUrl = firstCell[0].link;
        }

        console.log(`Row ${rowIndex} URL: ${videoUrl}`);

        // 模拟 localhost
        if (serviceUrl.includes("localhost")) {
            results.push({
                row: rowIndex,
                text: "【测试】本地服务无法连接，这是模拟文案",
                check: "review"
            });
            continue;
        }

        if (!videoUrl) {
            results.push({ row: rowIndex, text: "无URL", check: "skip" });
            continue;
        }

        const targetUrl = serviceUrl + "/process_video";
        console.log("请求目标:", targetUrl);

        try {
            const res = await fetch(targetUrl, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ video_url: videoUrl, row_index: rowIndex })
            });

            if (!res.ok) throw new Error("HTTP " + res.status);
            const data = await res.json();

            if (data.status === "success") {
                results.push({
                    row: rowIndex,
                    text: data.data.rewritten_text,
                    check: data.data.check_result
                });
            } else {
                results.push({ row: rowIndex, text: "错误: " + data.error_message, check: "error" });
            }
        } catch (e) {
            results.push({ row: rowIndex, text: "请求失败: " + e.message, check: "error" });
        }
    }

    return { results: results };
}
