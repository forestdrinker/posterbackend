async function main(args) {
    const videoDataJson = args.video_data_json || {};
    const startRow = parseInt(args.start_row || 2);
    const serviceUrl = args.service_url || "";

    const videoList = videoDataJson.values || [];
    const results = [];

    for (let i = 0; i < videoList.length; i++) {
        const rowIndex = startRow + i;
        const videoUrl = videoList[i][0] || "";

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

            const data = await res.json();

            if (data.status === "success") {
                results.push({
                    row: rowIndex,
                    text: data.data.rewritten_text,
                    check: data.data.check_result
                });
            } else {
                results.push({ row: rowIndex, text: "错误", check: "error" });
            }
        } catch (e) {
            results.push({ row: rowIndex, text: "异常", check: "error" });
        }
    }

    return { results: JSON.stringify(results) };
}
