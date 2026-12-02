# Exporta DDL de tabelas e views atuais do Athena para arquivos .sql locais.
# Leitura apenas: SHOW CREATE TABLE / SHOW CREATE VIEW.
$ErrorActionPreference = 'Stop'

$region = 'us-east-1'
$workgroup = 'primary'
$outputS3 = 's3://amzn-s3-games/athena-results/'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path

$objetos = @(
    @{ banco = 'rawg_silver'; nome = 'games'; tipo = 'TABLE'; pasta = 'silver' },
    @{ banco = 'rawg_silver'; nome = 'game_genres'; tipo = 'TABLE'; pasta = 'silver' },
    @{ banco = 'rawg_silver'; nome = 'game_developers'; tipo = 'TABLE'; pasta = 'silver' },
    @{ banco = 'rawg_gold'; nome = 'game_monetization'; tipo = 'TABLE'; pasta = 'gold' },
    @{ banco = 'rawg_gold'; nome = 'games_latest'; tipo = 'VIEW'; pasta = 'gold' },
    @{ banco = 'rawg_gold'; nome = 'game_genres_latest'; tipo = 'VIEW'; pasta = 'gold' },
    @{ banco = 'rawg_gold'; nome = 'genre_ranking'; tipo = 'VIEW'; pasta = 'gold' },
    @{ banco = 'rawg_gold'; nome = 'game_abandonment'; tipo = 'VIEW'; pasta = 'gold' },
    @{ banco = 'rawg_gold'; nome = 'game_popularity'; tipo = 'VIEW'; pasta = 'gold' },
    @{ banco = 'rawg_gold'; nome = 'developer_ranking'; tipo = 'VIEW'; pasta = 'gold' },
    @{ banco = 'rawg_gold'; nome = 'monetization_comparison'; tipo = 'VIEW'; pasta = 'gold' },
    @{ banco = 'rawg_gold'; nome = 'dashboard_games'; tipo = 'VIEW'; pasta = 'gold' }
)

foreach ($obj in $objetos) {
    $banco = $obj.banco
    $nome = $obj.nome
    $tipo = $obj.tipo
    $sql = "SHOW CREATE $tipo $nome"
    Write-Host "Exportando $banco.$nome ..." -ForegroundColor Cyan

    $queryId = & aws athena start-query-execution `
        --query-string $sql `
        --query-execution-context "Database=$banco,Catalog=AwsDataCatalog" `
        --result-configuration "OutputLocation=$outputS3" `
        --work-group $workgroup `
        --region $region `
        --query QueryExecutionId `
        --output text
    if ($LASTEXITCODE -ne 0 -or -not $queryId) {
        throw "Falha ao iniciar consulta: $banco.$nome"
    }
    $queryId = ($queryId | Out-String).Trim()

    $estado = ''
    for ($tentativa = 0; $tentativa -lt 60; $tentativa++) {
        $estado = & aws athena get-query-execution `
            --query-execution-id $queryId `
            --region $region `
            --query QueryExecution.Status.State `
            --output text
        if ($LASTEXITCODE -ne 0) { throw "Falha ao consultar execucao $queryId" }
        $estado = ($estado | Out-String).Trim()
        if ($estado -in @('SUCCEEDED', 'FAILED', 'CANCELLED')) { break }
        Start-Sleep -Seconds 1
    }
    if ($estado -ne 'SUCCEEDED') {
        $motivo = & aws athena get-query-execution `
            --query-execution-id $queryId `
            --region $region `
            --query QueryExecution.Status.StateChangeReason `
            --output text
        throw "Falha em $banco.$nome (estado: $estado): $motivo"
    }

    $json = & aws athena get-query-results `
        --query-execution-id $queryId `
        --region $region `
        --output json
    if ($LASTEXITCODE -ne 0) { throw "Falha ao ler o resultado de $banco.$nome" }
    $resultado = ($json | Out-String) | ConvertFrom-Json
    # SHOW CREATE pode retornar o DDL ja na primeira linha (sem cabecalho),
    # ou incluir um cabecalho antes do DDL. Nao descarte a primeira linha cegamente.
    $linhas = @($resultado.ResultSet.Rows | ForEach-Object {
        if ($_.Data -and $_.Data.Count -gt 0) {
            [string]$_.Data[0].VarCharValue
        }
    })
    $inicio = -1
    for ($i = 0; $i -lt $linhas.Count; $i++) {
        if ($linhas[$i] -match '(?i)^\s*CREATE\s+(EXTERNAL\s+)?(TABLE|VIEW)\b') {
            $inicio = $i
            break
        }
    }
    if ($inicio -lt 0) {
        $amostra = (($linhas | Select-Object -First 3) -join ' | ')
        throw "DDL nao encontrado em $banco.$nome (query $queryId). Primeiras linhas: $amostra"
    }
    $ddl = ($linhas[$inicio..($linhas.Count - 1)] -join "`n").Trim()
    if (-not $ddl.EndsWith(';')) { $ddl += ';' }
    $destinoDir = Join-Path $repoRoot ("sql\" + $obj.pasta)
    New-Item -ItemType Directory -Path $destinoDir -Force | Out-Null
    $destino = Join-Path $destinoDir ("$nome.sql")
    [System.IO.File]::WriteAllText($destino, "$ddl`n", ([System.Text.UTF8Encoding]::new($false)))
    Write-Host "  OK: sql/$($obj.pasta)/$nome.sql" -ForegroundColor Green
}
Write-Host "Concluido: 12 definicoes exportadas em sql/silver/ e sql/gold/." -ForegroundColor Green
