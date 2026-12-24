<p align="center"><img src="src/saygac/ui/qml/icons/app.svg" width="88" alt=""></p>
<h1 align="center">Saygac</h1>
<p align="center"><b>Süni intellekt agentlərinizdə hər tapşırığın neçəyə başa gəldiyini görün.</b><br>
Claude Code · Codex · OpenCode · Antigravity<br>
<a href="README.md">English</a> · Azərbaycanca</p>

Saygac kiçik Windows proqramıdır. Agentlərinizin onsuz da saxladığı jurnalları oxuyur və token, qiymət və vaxtı təkcə
ay üzrə yox, **tapşırıq üzrə** göstərir. Hər şey kompüterinizdə qalır. Proqramın dili hələlik ingiliscədir, şərtlər və
məxfilik siyasəti azərbaycanca da var.

![Əsas səhifə](docs/images/home.png)

## Quraşdırma

1. [Son buraxılışdan](https://github.com/srxnvseid/saygac/releases/latest) `Saygac-Setup` faylını yükləyin.
2. Açın. Administrator parolu lazım deyil.
3. Şərtləri və məxfilik siyasətini oxuyub qəbul edin. Keçmiş sessiyalarınız bir neçə saniyəyə görünəcək.

Quraşdırıcı hələ imzalanmadığı üçün Windows "Windows protected your PC" yaza bilər. SHA-256 kodunu buraxılış
qeydlərindəki ilə tutuşdurun, sonra **More info** və **Run anyway** seçin. Windows 10 və 11, 64-bit.

## Nə edir

- **Tapşırıq üzrə qiymət.** Eyni Git budağındakı iş, agenti dəyişsəniz də, bir tapşırıqdır. `main` budağında hər sessiya ayrıca tapşırıqdır.
- **Tapşırığı özünüz başladıb dayandıra bilərsiniz.** Həmin vaxt o qovluqda görülən hər iş ona yazılır.
- **Siz işləyərkən yazır.** Yeni cavablar bir neçə saniyəyə agenti və modeli ilə birlikdə görünür.
- **Ad dəyişmək, birləşdirmək, köçürmək** olur və hamısı geri qaytarılır.
- **Aylıq büdcə:** 80% və 100% olanda xəbər verir.
- **Öz qiymətləriniz** və **CSV ixracı**.

Antigravity token saylarını sənədləşdirmədiyi üçün onun yalnız sessiyaları və vaxtı görünür.

## Qiymət haqqında

Məbləğ eyni tokenlərin **API ilə** neçəyə başa gələcəyini göstərir. Abunəliyiniz varsa, planınızın qiymətini ödəyirsiniz,
yəni bu sizin hesabınız deyil.

## Məxfilik

Hesab, server və statistika yoxdur. Saygac yazdığınız sorğuları, cavabları və kodu heç vaxt saxlamır. Yalnız yeni versiya
üçün GitHub-a qoşulur, bunu da söndürə bilərsiniz.

[Məxfilik siyasəti](src/saygac/legal/privacy.az.md) · [İstifadə şərtləri](src/saygac/legal/terms.az.md)

Lisenziya: [MIT](LICENSE)
