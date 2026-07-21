$ErrorActionPreference = "Stop"
$token = "claw2026abc456def789ghi012jkl345"
$host = "127.0.0.1"
$ports = @(8791, 18789)
$paths = @('/', '/ws', '/api', '/gateway', '/connect')
$tried = @()

function Try-WS($url) {
    Write-Output "\nTrying: $url"
    $ws = New-Object System.Net.WebSockets.ClientWebSocket
    try {
        $uri = [System.Uri] $url
        $c = [Threading.CancellationToken]::None
        $ws.ConnectAsync($uri, $c).Wait(5000)
        if ($ws.State -ne [System.Net.WebSockets.WebSocketState]::Open) { Write-Output "Not open (state: $($ws.State))"; return $null }

        $enc = [System.Text.Encoding]::UTF8
        $id1 = "search-" + [guid]::NewGuid().ToString()
        $searchReq = @{ type = "req"; id = $id1; method = "skills.search"; params = @{ q = "白龙马"; limit = 6 } }
        $json = (ConvertTo-Json $searchReq -Depth 10)
        $bytes = $enc.GetBytes($json)
        $segment = New-Object System.ArraySegment[byte] ($bytes, 0, $bytes.Length)
        $ws.SendAsync($segment, [System.Net.WebSockets.WebSocketMessageType]::Text, $true, $c).Wait(3000)

        $buffer = New-Object byte[] 16384
        $seg = New-Object System.ArraySegment[byte] ($buffer, 0, $buffer.Length)
        $res = $ws.ReceiveAsync($seg, $c).Result
        $resp = $enc.GetString($buffer, 0, $res.Count)
        Write-Output ("Received: {0}" -f $resp)

        # try parse JSON and find slug(s)
        try {
            $obj = ConvertFrom-Json $resp -ErrorAction Stop
            if ($obj -and $obj.ok -eq $true -and $obj.payload) { $payload = $obj.payload } else { $payload = $obj }
            $slugs = @()
            if ($payload -is [System.Array]) {
                foreach ($it in $payload) { if ($it.slug) { $slugs += $it.slug } elseif ($it?.id) { $slugs += $it.id } }
            }
            elseif ($payload.items) {
                foreach ($it in $payload.items) { if ($it.slug) { $slugs += $it.slug } elseif ($it?.id) { $slugs += $it.id } }
            }
            if ($slugs.Count -gt 0) {
                Write-Output "Found slugs: $($slugs -join ', ')"
                return @{ ws = $ws; url = $url; slugs = $slugs }
            }
        }
        catch {
            Write-Output "Failed to parse search response as JSON: $_"
        }

        # close
        $ws.Dispose()
        return $null
    }
    catch {
        Write-Output "Error connecting or exchanging: $_"
        try { $ws.Dispose() } catch {}
        return $null
    }
}

$found = $null
foreach ($p in $ports) {
    foreach ($pa in $paths) {
        $u = 'ws://' + $host + ':' + $p + $pa + '?token=' + $token
        if ($tried -contains $u) { continue }
        $tried += $u
        $r = Try-WS $u
        if ($r) { $found = $r; break }
    }
    if ($found) { break }
}

if (-not $found) {
    Write-Output "No working WS endpoint discovered. Exiting."
    exit 2
}

# If found, attempt install with first slug
$ws = $found.ws
$slug = $found.slugs[0]
Write-Output "Attempting install of slug: $slug on $($found.url)"
$id2 = "install-" + [guid]::NewGuid().ToString()
$installReq = @{ type = "req"; id = $id2; method = "skills.install"; params = @{ source = "clawhub"; slug = $slug } }
$enc = [System.Text.Encoding]::UTF8
$json2 = (ConvertTo-Json $installReq -Depth 10)
$bytes2 = $enc.GetBytes($json2)
$segment2 = New-Object System.ArraySegment[byte] ($bytes2, 0, $bytes2.Length)
$ws.SendAsync($segment2, [System.Net.WebSockets.WebSocketMessageType]::Text, $true, [Threading.CancellationToken]::None).Wait(5000)
$buffer2 = New-Object byte[] 16384
$seg2 = New-Object System.ArraySegment[byte] ($buffer2, 0, $buffer2.Length)
$res2 = $ws.ReceiveAsync($seg2, [Threading.CancellationToken]::None).Result
$resp2 = $enc.GetString($buffer2, 0, $res2.Count)
Write-Output ("Install response: {0}" -f $resp2)

# cleanup
try { $ws.Dispose() } catch {}

