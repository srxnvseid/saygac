<p align="center"><img src="src/saygac/ui/qml/icons/app.svg" width="88" alt=""></p>
<h1 align="center">Saygac</h1>
<p align="center"><b>Süni intellekt agentlərinizdə hər tapşırığın neçəyə başa gəldiyini görün.</b><br>
Claude Code · Codex · GitHub Copilot · OpenCode · Gemini CLI · Cline · Roo Code<br>
Kilo Code · Qwen Code · Goose · Pi · Antigravity · Grok Build · DeepSeek Harness · Kimi Code · Cursor<br>
<a href="README.md">English</a> · Azərbaycanca · <a href="README.ru.md">Русский</a></p>

Saygac kiçik Windows proqramıdır. Agentlərinizin onsuz da saxladığı jurnalları oxuyur və token, qiymət və vaxtı təkcə
ay üzrə yox, **tapşırıq üzrə** göstərir. Hər şey kompüterinizdə qalır. Proqramın dili hələlik ingiliscədir, şərtlər və
məxfilik siyasəti azərbaycanca da var.

![Əsas səhifə: son 30 günün xərci, agentlər üzrə qrafik və davam edən tapşırıq](docs/images/home.png)

## Quraşdırma

1. [Son buraxılışdan](https://github.com/srxnvseid/saygac/releases/latest) `Saygac-Setup` faylını yükləyin.
2. Açın. Administrator parolu lazım deyil.
3. Şərtləri və məxfilik siyasətini oxuyub qəbul edin. Keçmiş sessiyalarınız bir neçə saniyəyə görünəcək.

Quraşdırıcı hələ imzalanmadığı üçün Windows "Windows protected your PC" yaza bilər. SHA-256 kodunu buraxılış
qeydlərindəki ilə tutuşdurun, sonra **More info** və **Run anyway** seçin. Windows 10 və 11, 64-bit.

## Nə edir

- **Tapşırıq üzrə qiymət.** Eyni Git budağındakı iş, agenti dəyişsəniz də, bir tapşırıqdır. `main` budağında hər sessiya ayrıca tapşırıqdır.
- **Tapşırığı özünüz başladıb dayandıra bilərsiniz.** Həmin vaxt agentlərinizin o qovluqda gördüyü hər iş ona yazılır.
- **Siz işləyərkən yazır.** Yeni cavablar bir neçə saniyəyə agenti və modeli ilə birlikdə görünür.
- **Ad dəyişmək, birləşdirmək, köçürmək.** Sessiyaları aid olduqları yerə qoyun. Hər dəyişikliyi geri qaytarmaq olar.
- **Rəqəmlər hər yerdə eynidir.** Hər cavab yalnız bir tapşırığa aiddir, ona görə tapşırıqlar, sessiyalar, agentlər və cəmlər həmişə düz gəlir.
- **Saatın yanında.** İkonun üzərinə gələndə bugünkü xərc görünür. Klikləyəndə agentlər üzrə bu gün, bu ay və davam edən tapşırıq açılır.
- **Aylıq büdcə:** 80% və 100% olanda xəbər verir.
- **Əslində nə qədər ödəyirsiniz:** planlarınızı və əlavə kreditləri yazın, istifadənizin API qiyməti ilə dəyərini və pulunuzun
  təxminən nə qədərinin hər tapşırığa getdiyini görün.
- **Öz qiymətləriniz.** Model yenidirsə və ya sizə daha ucuz başa gəlirsə, qiyməti özünüz yazın. Bilinməyən qiymət sıfır kimi yox, bilinməyən kimi göstərilir.
- **CSV ixracı:** bütün məlumatlar.
- **Yeniləmə** arxa planda yüklənir, yalnız siz razı olanda quraşdırılır, əvvəlki versiyaya qayıtmaq da olar.

<img src="docs/images/tray.png" width="300" alt="Saatın yanında: agentlər üzrə bu gün, bu ay və davam edən tapşırıq">

![İki agentli bir tapşırıq: qiymət, token növləri, modellər və sessiyalar](docs/images/task.png)

## Nəyi oxuya bilir

| Agent | Sessiyalar | Token və qiymət | Haradan oxuyur |
|---|---|---|---|
| Claude Code | Bəli | Bəli | `~/.claude/projects` |
| Codex | Bəli | Bəli | `~/.codex/sessions` |
| GitHub Copilot, əmr sətri və VS Code agenti | Bəli | Bəli, özünün yazdığı qiymət | `~/.copilot/session-state` |
| OpenCode | Bəli | Bəli, özü qiymət yazıbsa, həmin qiymət | `~/.local/share/opencode` |
| Gemini CLI | Bəli | Bəli | `~/.gemini/tmp` |
| Cline | Bəli | Bəli, özü qiymət yazıbsa, həmin qiymət | VS Code, `~/.cline/data` |
| Roo Code | Bəli | Bəli, özü qiymət yazıbsa, həmin qiymət | VS Code |
| Kilo Code | Bəli | Bəli, özü qiymət yazıbsa, həmin qiymət | VS Code, `~/.local/share/kilo` |
| Qwen Code | Bəli | Bəli | `~/.qwen/projects` |
| Goose 1.42 və daha yeni | Bəli | Bəli, özü qiymət yazıbsa, həmin qiymət | `%APPDATA%\Block\goose` |
| Pi | Bəli | Bəli, özü qiymət yazıbsa, həmin qiymət | `~/.pi/agent/sessions` |
| Antigravity | Bəli | Bəli | `~/.gemini/antigravity`, `antigravity-ide` |
| Grok Build | Bəli | Bəli, özü qiymət yazıbsa, həmin qiymət | `~/.grok/sessions` |
| DeepSeek Harness | Bəli | Bəli | `~/.dsh/sessions` |
| Kimi Code | Bəli | Bəli | `~/.kimi-code/sessions`, `~/.kimi/sessions` |
| Cursor | Bəli | Xeyr, onları onlayn hesabınızda saxlayır | `%APPDATA%\Cursor` |

Claude Code, Codex, GitHub Copilot, OpenCode və Antigravity real jurnallarla yoxlanılıb. Qalanları dərc olunmuş jurnal formatlarına
əsaslanır və uydurma fayllarla sınanıb. Rəqəm səhv görünsə, GitHub-da issue açın.

`CLAUDE_CONFIG_DIR`, `CODEX_HOME`, `COPILOT_HOME`, `GEMINI_CLI_HOME`, `GOOSE_PATH_ROOT`, `PI_CODING_AGENT_DIR`, `GROK_HOME`,
`DSH_HOME`, `KIMI_CODE_HOME` və `XDG_DATA_HOME` dəyişənləri nəzərə alınır.

## Qiymət haqqında

Məbləğ eyni tokenlərin **API ilə** neçəyə başa gələcəyini göstərir. Abunəliyiniz varsa, planınızın qiymətini ödəyirsiniz,
yəni bu sizin hesabınız deyil. Keşin oxunması və yazılması, uzun sorğuların daha yüksək qiyməti, Claude üçün sürətli rejim və
veb axtarış da hesaba qatılır. DeepSeek-in sıx saatlardakı yüksək qiyməti də nəzərə alınır, Çin bayramlarındakı endirimi isə
yox. Endirimlər, vergilər, regional qiymətlər və Codex-in sürət rejimləri hesaba qatılmır. Qiymətlər yoxlanıldığı tarixlə
birlikdə [prices.json](src/saygac/prices.json) faylındadır.

## Məxfilik

Hesab, server və statistika yoxdur. Saygac yazdığınız sorğuları, cavabları və kodu heç vaxt saxlamır. Kompüterinizdəki
bazada yalnız rəqəmlər, sessiya başlıqları, qovluq yolları və budaq adları qalır. Proqram yalnız yeni versiyanı yoxlamaq
və yükləmək üçün GitHub-a qoşulur, bunu da söndürə bilərsiniz.

[Məxfilik siyasəti](src/saygac/legal/privacy.az.md) · [İstifadə şərtləri](src/saygac/legal/terms.az.md) · [Təhlükəsizlik](SECURITY.md) (ingiliscə)

## Mənbə kodundan işə salmaq

```powershell
git clone https://github.com/srxnvseid/saygac
cd saygac
python -m venv .venv
.venv\Scripts\pip install -e .[dev]
.venv\Scripts\python -m saygac --demo
```

`--demo` uydurma məlumat göstərir. Onsuz Saygac öz jurnallarınızı oxuyur. Quraşdırıcını özünüz yığmaq üçün
[docs/BUILD.md](docs/BUILD.md) faylına baxın. Yeni agent əlavə etmək üçün [readers.py](src/saygac/readers.py) faylında bir sinif yazın.

## Lisenziya

[MIT](LICENSE). Saygac bu agentləri hazırlayanların heç biri tərəfindən hazırlanmayıb və təsdiqlənməyib.
[Saygac-da istifadə olunan başqa proqramlar](docs/THIRD-PARTY.md).
