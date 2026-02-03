async function main(args) {
    const readRowsOutput = args.read_rows_output || {};
    const startRow = parseInt(args.start_row || 2);
    const serviceUrl = args.service_url || "";

    console.log("开始批量处理");
    console.log("服务地址: " + serviceUrl);

    let outputData;
    if (typeof readRowsOutput === 'string') {
        outputData = JSON.parse(readRowsOutput);
    } else {
        outputData = readRowsOutput;
    }

    const videoDataList = (outputData.data && outputData.data.values) || [];

    if (videoDataList.length === 0) {
        console.log("警告: 没有数据");
        return { results: JSON.stringify([]) };
    }

    console.log("读取到数据行数: " + videoDataList.length);

    const results = [];

    for (let i = 0; i < videoDataList.length; i++) {
        const videoRow = videoDataList[i];
        const rowIndex = startRow + i;

        const videoUrl = (videoRow && videoRow[0]) || "";

        if (!videoUrl || videoUrl.trim() === "") {
            console.log("第 " + rowIndex + " 行: 跳过");
            results.push({
                row: rowIndex,
                success: false,
                text: "无视频URL",
                check: "skip"
            });
            continue;
        }

        console.log("处理第 " + rowIndex + " 行");

        try {
            const response = await fetch(serviceUrl + "/process_video", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    video_url: videoUrl,
                    row_index: rowIndex
                }),
                timeout: 600000
            });

            if (!response.ok) {
                throw new Error("HTTP错误: " + response.status);
            }

            const result = await response.json();

            if (result.status === "success") {
                const data = result.data || {};
                results.push({
                    row: rowIndex,
                    success: true,
                    text: data.rewritten_text || "",
                    check: data.check_result || "",
                    original: data.original_text || "",
                    mp3_url: data.mp3_url || ""
                });
                console.log("成功: " + (data.check_result || ""));
            } else {
                const errorMsg = result.error_message || "未知错误";
                results.push({
                    row: rowIndex,
                    success: false,
                    text: "错误: " + errorMsg,
                    check: "error"
                });
                console.log("失败: " + errorMsg);
            }
        } catch (error) {
            const errorMsg = error.message || String(error);
            results.push({
                row: rowIndex,
                success: false,
                text: "异常: " + errorMsg,
                check: "error"
            });
            console.log("异常: " + errorMsg);
        }

        await new Promise(resolve => setTimeout(resolve, 1000));
    }

    const successCount = results.filter(r => r.success).length;
    console.log("处理完成！成功: " + successCount + "/" + results.length);

    return {
        results: JSON.stringify(results)
    };
}
