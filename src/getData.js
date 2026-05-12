const { DynamoDBClient } = require("@aws-sdk/client-dynamodb");
const { DynamoDBDocumentClient, GetCommand } = require("@aws-sdk/lib-dynamodb");

// Initialize clients (these remain across warm invocations)
const client = new DynamoDBClient({});
const docClient = DynamoDBDocumentClient.from(client);

// Global state for cold start tracking and caching
let isColdStart = true;
let cache = null; // In-memory cache

exports.handler = async (event, context) => {
    const startTime = Date.now();
    
    // Check if this is a prewarming invocation
    if (event.warmup === true) {
        console.log("Prewarm invocation received. Returning early.");
        isColdStart = false; // The function is now warm
        return { statusCode: 200, body: "Warmed" };
    }

    let currentColdStartStatus = isColdStart;
    const tableName = process.env.TABLE_NAME;
    const idToFetch = "1"; // Default test ID
    
    let data = null;
    let cacheHit = false;

    // Check cache
    if (cache && cache.id === idToFetch) {
        data = cache.data;
        cacheHit = true;
    } else {
        // Fetch from DynamoDB
        try {
            const command = new GetCommand({
                TableName: tableName,
                Key: { id: idToFetch },
            });
            const response = await docClient.send(command);
            data = response.Item ? response.Item.data : "No data found";
            
            // Store in cache
            cache = { id: idToFetch, data: data };
        } catch (error) {
            console.error("DynamoDB fetch error:", error);
            data = "Error fetching data";
        }
    }

    const endTime = Date.now();
    const latency = endTime - startTime;

    // After the first invocation, it's no longer a cold start
    isColdStart = false;

    // We can also extract the actual init duration if available, but Lambda billing includes it
    // Alternatively, we use CloudWatch metrics, but we log the application-level latency here.
    const responsePayload = {
        data,
        latencyMs: latency,
        coldStart: currentColdStartStatus,
        cacheHit
    };

    console.log(JSON.stringify({
        message: "Invocation complete",
        latencyMs: latency,
        coldStart: currentColdStartStatus,
        cacheHit: cacheHit
    }));

    return {
        statusCode: 200,
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(responsePayload)
    };
};
