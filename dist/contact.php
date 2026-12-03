<?php
/**
 * Coding Key LLP — contact form handler for Hostinger (PHP mail()).
 *
 * Before going live:
 *   1. In hPanel -> Emails, make sure the FROM_ADDRESS mailbox below exists on
 *      the codingkeyllp.com domain (Hostinger rejects mail "from" addresses it doesn't host).
 *   2. Set TO_ADDRESS to the inbox that should receive enquiries.
 */
declare(strict_types=1);

const TO_ADDRESS   = 'codingkeyllp@gmail.com';
const FROM_ADDRESS = 'no-reply@codingkeyllp.com';
const MIN_SECONDS  = 3;     // reject forms submitted faster than a human could
const RATE_LIMIT   = 5;     // max submissions per IP per hour

$wantsJson = stripos($_SERVER['HTTP_ACCEPT'] ?? '', 'application/json') !== false;

function respond(bool $ok, string $error = '', int $code = 200): void {
    global $wantsJson;
    http_response_code($code);
    if ($wantsJson) {
        header('Content-Type: application/json; charset=utf-8');
        echo json_encode($ok ? ['ok' => true] : ['ok' => false, 'error' => $error]);
    } else {
        // Non-JS fallback: bounce back to the contact page.
        header('Location: contact.html' . ($ok ? '?sent=1' : '?error=1'), true, 303);
    }
    exit;
}

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    header('Allow: POST');
    respond(false, 'Method not allowed.', 405);
}

// Same-origin check (blocks cross-site form posts).
$origin = $_SERVER['HTTP_ORIGIN'] ?? '';
if ($origin !== '') {
    $host = parse_url($origin, PHP_URL_HOST);
    if ($host === null || strcasecmp((string)$host, (string)($_SERVER['HTTP_HOST'] ?? '')) !== 0) {
        respond(false, 'Invalid request origin.', 403);
    }
}

// Honeypot: real users never fill this.
if (!empty($_POST['website'])) {
    respond(true); // pretend success to bots
}

// Timing check.
$t = (int)($_POST['_t'] ?? 0);
if ($t > 0 && (time() * 1000 - $t) < MIN_SECONDS * 1000) {
    respond(false, 'Please take a moment to complete the form and try again.', 429);
}

// Simple per-IP rate limit stored in the system temp dir.
$ip = $_SERVER['REMOTE_ADDR'] ?? 'unknown';
$rlFile = sys_get_temp_dir() . '/ck_rl_' . hash('sha256', $ip);
$now = time();
$hits = [];
if (is_file($rlFile)) {
    $hits = array_filter(
        array_map('intval', explode(',', (string)@file_get_contents($rlFile))),
        fn($ts) => $ts > $now - 3600
    );
}
if (count($hits) >= RATE_LIMIT) {
    respond(false, 'Too many messages from your network. Please email us directly.', 429);
}

function clean(string $key, int $max): string {
    $v = trim((string)($_POST[$key] ?? ''));
    $v = str_replace(["\r", "\0"], '', $v);
    return mb_substr($v, 0, $max);
}
function oneLine(string $v): string {
    return trim(preg_replace('/[\r\n\t]+/', ' ', $v) ?? '');
}

$name    = oneLine(clean('name', 100));
$email   = oneLine(clean('email', 150));
$phone   = oneLine(clean('phone', 30));
$company = oneLine(clean('company', 120));
$service = oneLine(clean('service', 40));
$message = clean('message', 4000);

$services = [
    'cybersecurity' => 'Cybersecurity / Penetration testing',
    'ai'            => 'AI & Machine Learning',
    'software'      => 'Software / App development',
    'managed-it'    => 'Managed IT services',
    'training'      => 'Training / Internships',
    'other'         => 'Something else',
];

if ($name === '' || $message === '' || mb_strlen($message) < 10) {
    respond(false, 'Please fill in your name and a short message.', 422);
}
if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
    respond(false, 'Please enter a valid email address.', 422);
}
if (!isset($services[$service])) {
    respond(false, 'Please choose the service you are interested in.', 422);
}

$subject = 'Website enquiry: ' . $services[$service] . ' (' . $name . ')';
$body = "New enquiry from codingkeyllp.com\n"
      . "----------------------------------------\n"
      . "Name:     {$name}\n"
      . "Email:    {$email}\n"
      . "Phone:    " . ($phone !== '' ? $phone : '-') . "\n"
      . "Company:  " . ($company !== '' ? $company : '-') . "\n"
      . "Service:  {$services[$service]}\n"
      . "IP:       {$ip}\n"
      . "Time:     " . gmdate('Y-m-d H:i:s') . " UTC\n"
      . "----------------------------------------\n\n"
      . $message . "\n";

$headers = [
    'From' => 'Coding Key Website <' . FROM_ADDRESS . '>',
    'Reply-To' => $email,   // validated above; contains no CR/LF
    'MIME-Version' => '1.0',
    'Content-Type' => 'text/plain; charset=UTF-8',
    'X-Mailer' => 'CK-Contact',
];

$encodedSubject = '=?UTF-8?B?' . base64_encode($subject) . '?=';
$sent = @mail(TO_ADDRESS, $encodedSubject, $body, $headers, '-f' . FROM_ADDRESS);

if (!$sent) {
    respond(false, 'We could not send your message right now. Please email codingkeyllp@gmail.com.', 500);
}

$hits[] = $now;
@file_put_contents($rlFile, implode(',', $hits), LOCK_EX);
respond(true);
