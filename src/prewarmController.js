const { CloudWatchClient, GetMetricStatisticsCommand } = require("@aws-sdk/client-cloudwatch");
const { LambdaClient, InvokeCommand } = require("@aws-sdk/client-lambda");

const cwClient = new CloudWatchClient({});
const lambdaClient = new LambdaClient({});

exports.handler = async (event, context) => {
    const targetFunctionName = process.env.TARGET_FUNCTION_NAME;
    
    // We want to check the invocation count for the target function in the last 1 minute
    const endTime = new Date();
    const startTime = new Date(endTime.getTime() - 60 * 1000); // 1 minute ago

    try {
        const metricCommand = new GetMetricStatisticsCommand({
            Namespace: "AWS/Lambda",
            MetricName: "Invocations",
            Dimensions: [
                { Name: "FunctionName", Value: targetFunctionName }
            ],
            StartTime: startTime,
            EndTime: endTime,
            Period: 60, // 60 seconds
            Statistics: ["Sum"]
        });

        const metricData = await cwClient.send(metricCommand);
        
        let totalInvocationsLastMinute = 0;
        if (metricData.Datapoints && metricData.Datapoints.length > 0) {
            totalInvocationsLastMinute = metricData.Datapoints[0].Sum || 0;
        }

        const requestsPerSecond = totalInvocationsLastMinute / 60;
        console.log(`Current Request Rate: ${requestsPerSecond.toFixed(2)} req/sec`);

        // Threshold-based Adaptive Logic
        // If > 10/sec: enable prewarming by invoking the lambda concurrently
        // If < 2/sec: disable prewarming (do nothing)
        
        if (requestsPerSecond > 10) {
            console.log("High load detected. Enabling prewarming...");
            
            // Invoke the target function multiple times concurrently to keep multiple environments warm
            const invokePromises = [];
            const CONCURRENT_WARMUPS = 5; 
            
            for (let i = 0; i < CONCURRENT_WARMUPS; i++) {
                const invokeCmd = new InvokeCommand({
                    FunctionName: targetFunctionName,
                    InvocationType: "Event", // Asynchronous invocation
                    Payload: JSON.stringify({ warmup: true })
                });
                invokePromises.push(lambdaClient.send(invokeCmd));
            }
            
            await Promise.all(invokePromises);
            console.log(`Successfully sent ${CONCURRENT_WARMUPS} warmup invocations.`);
            
        } else if (requestsPerSecond < 2) {
            console.log("Low load detected. Disabling prewarming.");
            // Do nothing, let the environments naturally expire
        } else {
            console.log("Normal load detected. No action taken.");
        }

    } catch (error) {
        console.error("Error in Prewarm Controller:", error);
    }
};
