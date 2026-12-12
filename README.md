
# ParkEase – Sistemi i Menaxhimit të Parkingjeve

## Rreth projektit

ParkEase është një aplikacion web i krijuar për të lehtësuar menaxhimin e parkingjeve dhe organizimin e hapësirave të parkimit. Sistemi u mundëson përdoruesve të shikojnë parkingjet, të rezervojnë hapësira dhe të menaxhojnë rezervimet dhe pagesat e tyre. Gjithashtu, ofron një panel administrimi për menaxhimin e të gjitha aktiviteteve kryesore të sistemit.

Projekti synon të ofrojë një mënyrë më të organizuar dhe efikase për administrimin e parkingjeve, duke përmirësuar komunikimin ndërmjet përdoruesve dhe administratorëve.

## Funksionalitetet kryesore

### Për përdoruesit
- Krijimi i llogarisë dhe kyçja në sistem.
- Shikimi i parkingjeve dhe hapësirave të disponueshme.
- Krijimi i rezervimeve për hapësirat e parkimit.
- Shikimi dhe menaxhimi i rezervimeve personale.
- Anulimi i rezervimeve sipas rregullave të sistemit.
- Shikimi i informatave dhe statuseve të pagesave.
- Menaxhimi i profilit personal.
- Pranimi dhe leximi i njoftimeve.

### Për administratorët
- Menaxhimi i parkingjeve.
- Shtimi, përditësimi dhe menaxhimi i hapësirave të parkimit.
- Shikimi dhe menaxhimi i rezervimeve.
- Konfirmimi dhe administrimi i statusit të rezervimeve.
- Menaxhimi i pagesave.
- Menaxhimi i përdoruesve.
- Shikimi i statistikave dhe informacioneve për aktivitetin e sistemit.
- Menaxhimi i njoftimeve.

## Menaxhimi i rezervimeve dhe pagesave

Sistemi kontrollon disponueshmërinë e hapësirave dhe parandalon rezervimet që mbivendosen për të njëjtën hapësirë. Rezervimet kanë statuse të ndryshme, të cilat pasqyrojnë gjendjen e tyre gjatë procesit të menaxhimit.

Pagesat lidhen me rezervimet përkatëse dhe llogariten sipas kohëzgjatjes së rezervimit. Rregulli i çmimit i përdorur në projekt është 1 € për çdo periudhë 90-minutëshe ose pjesë të saj.

## Njoftimet dhe statistikat

ParkEase përfshin sistem njoftimesh për t'i informuar përdoruesit rreth veprimeve dhe ndryshimeve që lidhen me rezervimet dhe pagesat e tyre.

Paneli i administratorit përmban gjithashtu një faqe statistikash, e cila ndihmon në paraqitjen dhe përcjelljen e aktivitetit të sistemit.

## Përfundimi automatik i rezervimeve

Sistemi përmban funksionalitetin për përditësimin e rezervimeve të konfirmuara pasi të ketë përfunduar koha e tyre. Në mjedisin lokal të zhvillimit, ky proces është konfiguruar të ekzekutohet periodikisht përmes Windows Task Scheduler.

## Teknologjitë e përdorura

- **Python** – gjuhë programuese për logjikën e aplikacionit.
- **Django** – framework për zhvillimin e pjesës së serverit.
- **Django REST Framework** – për krijimin dhe menaxhimin e API-ve.
- **MySQL** – për ruajtjen dhe menaxhimin e të dhënave.
- **HTML** – për strukturën e faqeve.
- **CSS** – për dizajnin dhe paraqitjen vizuale.
- **JavaScript** – për ndërveprimin dhe funksionalitetet dinamike të ndërfaqes.

## Struktura e aplikacionit

Projekti është organizuar në dy pjesë kryesore:

- **Backend:** përmban logjikën e aplikacionit, menaxhimin e të dhënave, autentifikimin, validimet dhe API-të.
- **Frontend:** përmban faqet dhe komponentët e ndërfaqes për përdoruesit dhe administratorët.

Kjo ndarje ndihmon në organizimin dhe mirëmbajtjen e projektit.

## Testimi

Projekti përmban teste automatike për kontrollimin e funksionaliteteve kryesore, përfshirë validimet, rezervimet, pagesat dhe autorizimet.

Gjatë verifikimit të fundit, të 29 testet automatike përfunduan me sukses.

## Qëllimi i projektit

Qëllimi i ParkEase është të demonstrojë zhvillimin e një sistemi të integruar për menaxhimin e parkingjeve, duke kombinuar administrimin e hapësirave, rezervimet, pagesat, autentifikimin dhe raportimin në një platformë të vetme.
