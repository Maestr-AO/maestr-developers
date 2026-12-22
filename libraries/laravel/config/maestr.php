<?php
declare(strict_types=1);

return [
    'environment' => env('MAESTR_ENVIRONMENT', 'test'),
    'workspace_id' => env('MAESTR_WORKSPACE_ID'),
    'api_key' => env('MAESTR_API_KEY'),
    'webhook_secret' => env('MAESTR_WEBHOOK_SECRET'),
];
