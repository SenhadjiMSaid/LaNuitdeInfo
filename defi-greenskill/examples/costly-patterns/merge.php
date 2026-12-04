<?php
// gs-php-array-merge-in-loop: collect paginated API results (2,000 pages x 50 items, served from memory).
$pages = (int)(getenv('N') ?: 2000);
function fetch_page(int $p): array { $items = []; for ($i = 0; $i < 50; $i++) { $items[] = ['id' => $p * 50 + $i, 'v' => ($p * 31 + $i) % 97]; } return $items; }
if (getenv('VARIANT') === 'after') {
    $chunks = [];
    for ($p = 0; $p < $pages; $p++) { $chunks[] = fetch_page($p); }
    $all = array_merge(...$chunks);   // merge once
} else {
    $all = [];
    for ($p = 0; $p < $pages; $p++) { $all = array_merge($all, fetch_page($p)); }  // copies everything each page
}
$sum = 0; foreach ($all as $it) { $sum += $it['v']; }
echo count($all), ' ', $sum, ' ', $all[count($all) - 1]['id'], PHP_EOL;
