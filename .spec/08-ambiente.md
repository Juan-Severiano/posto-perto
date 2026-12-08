# Ambiente

Testado num Mac Apple Silicon com macOS 27.2, Xcode 27.2 (SDK iOS 27.2, Swift 6.4.2), Android SDK em `~/Library/Android/sdk` com os AVDs `Pixel_10` e `Medium_Phone`.

## Instalação (uma vez)

```bash
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y
source "$HOME/.cargo/env"
```

No fish: `fish_add_path ~/.cargo/bin`.

```bash
curl -fsSL https://bun.sh/install | BUN_INSTALL=~/.bun-1.4.2 bash -s bun-v1.4.2
export PATH="$HOME/.bun-1.4.2/bin:$PATH"     # nas sessões em que for mexer no Exact
bun --version                                # 1.4.2
```

```bash
git clone https://github.com/expo/exact.git ~/Developer/OpenSource/exact
cd ~/Developer/OpenSource/exact && bun scripts/exact.mjs setup     # alguns minutos; baixa toolchains, Chromium, Hermes
bun scripts/exact.mjs setup --check --platform ios --device
bun scripts/exact.mjs setup --check --platform android
```

O Exact muda todo dia. Para atualizar: `git -C ~/Developer/OpenSource/exact pull`, e no app `bun exact.mjs update`, `bun exact.mjs contract migrate app.contract`, `bun exact.mjs lock`.

## Criar o app (P2)

```bash
bun ~/Developer/OpenSource/exact/scripts/exact.mjs new ~/Developer/OpenSource/posto-perto \
  --name "Posto Perto" --bundle-id com.juansev.postoperto --with ios,android
cd ~/Developer/OpenSource/posto-perto
bun exact.mjs --help                       # cria o link .exact/checkout
bun exact.mjs pattern tabs                 # base de abas
bun exact.mjs contract types app.contract -o app.contract.d.ts
```

Se `posto-perto/` já existir só com `.spec/`, conferir se o `new` aceita a pasta; senão criar em `/tmp/posto-perto-new` e mover o conteúdo para dentro, mantendo `.spec/`.

## Dia a dia

| Para | Comando |
|---|---|
| Ver na web, recarregando ao salvar | `bun exact.mjs web` (http://127.0.0.1:8765/) |
| App no simulador, recarga ao salvar | `bun exact.mjs dev --ios` |
| App no emulador, recarga ao salvar | `bun exact.mjs dev --android` |
| Build iOS para a pessoa ver | `bun exact.mjs ios --run` |
| Primeiro build iOS (10 a 15 min, em segundo plano) | `bun exact.mjs ios --prebuild` |
| Testes de UI | `bun exact.mjs test web` / `test ios` / `test android` |
| Dirigir na mão | `bun exact.mjs agent ios --permission geolocation=granted "tap tab-mapa" "screenshot .exact/mapa.png"` |
| Consultar sintaxe | `bun exact.mjs contract vocab <nomes>` |
| Instalar no iPhone de alguém | `bun exact.mjs share` (link AppDrop) |
| Dados reais em vez das fixtures | `DATA_BASE_URL=https://juan-severiano.github.io/posto-perto bun exact.mjs ios --run` |

Android: `ANDROID_SERIAL` escolhe o aparelho. Iniciar o emulador: `~/Library/Android/sdk/emulator/emulator -avd Pixel_10`.

Arquivos de rascunho vão em `.exact/` (não deixam o build velho). Scripts auxiliares versionados vão em `tools/`.

## Photon local (geocodificação do CE)

```bash
java -jar ~/geocode-measure/photon-1.3.0.jar serve -data-dir ~/geocode-measure/photon-data
curl 'http://127.0.0.1:2322/api?q=Rua%20Domingos%20Calazans%20518%20Juazeiro%20do%20Norte&limit=1'
```

## Variáveis de ambiente (só os nomes; valores nunca em arquivo versionado)

| Nome | Para | Onde |
|---|---|---|
| `DATA_BASE_URL` | origem do JSON | shell, ao rodar com dados reais |
| `EXACT_GOOGLE_MAPS_API_KEY` | mapa no Android (release) | shell de quem builda |
| `PHOTON_URL` | pipeline com Photon local | shell |
| `ANDROID_SERIAL`, `EXACT_SIM` | escolher aparelho | shell |
