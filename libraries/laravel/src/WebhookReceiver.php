<?php
declare(strict_types=1);

namespace Maestr\Laravel;

use Illuminate\Http\Request;
use Maestr\Checkout\Client;
use Maestr\Checkout\MaestrException;
use Maestr\Checkout\Webhook;

final class WebhookReceiver
{
    public function __construct(
        private readonly Client $client,
        #[\SensitiveParameter] private readonly string $secret,
        #[\SensitiveParameter] string $apiKey
    ) {
        if ($secret === '' || $apiKey === '' || $secret === $apiKey) {
            throw new MaestrException('configuration');
        }
    }

    public function __debugInfo(): array
    {
        return [];
    }

    private function signatureInputs(#[\SensitiveParameter] Request $request): array
    {
        $times = $request->headers->all('x-maestr-timestamp');
        $signatures = $request->headers->all('x-maestr-signature');
        if (!$request->isMethod('POST') || count($times) !== 1 || count($signatures) !== 1) {
            throw new MaestrException('signature');
        }
        return [$request->getContent(), $times[0], $signatures[0], $this->secret];
    }

    public function verify(#[\SensitiveParameter] Request $request): array
    {
        return Webhook::verify(...$this->signatureInputs($request));
    }

    public function confirmPayment(#[\SensitiveParameter] Request $request, array $storedOrder): array
    {
        return $this->client->confirmPayment(...[...$this->signatureInputs($request), $storedOrder]);
    }
}
