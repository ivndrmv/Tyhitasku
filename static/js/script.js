/* 
 * Kirjeldus: See on Javascript mis muudab avalehel otsinguribal sõnu.
          Juhul kui kasutaja pole teinud mõnda aega otsingu riba aktiivseks,
          muudab sujuvalt algse teksti (Mida soovid soodsamalt leida?) -> soovitus -> teine soovitus -> ja nii edasi.
          Kui kasutaja teeb otsinguriba aktiivseks siis toob tagasi algse teksti (Mida soovi soodsamalt leida?).
 * Viide: See kood on kokku pandud mitmetest allikatest ja videotest:
           Allikad:  
                     Algolia. (u.a.). Animated placeholders. Algolia Docs.
                     https://www.algolia.com/doc/guides/solutions/ecommerce/search/autocomplete/animated-placeholder

                     Maketechstuff. (2023, 27. september). Create custom dynamic placeholder using
                     HTML, CSS & JavaSscript. Step by step. Make Tech Stuff.
                     https://maketechstuffs.blogspot.com/2023/09/create-custom-dynamic-placeholder.html

                     Maboud, I. (2020, 9. oktoober). Let's create an expandable search bar on
                     vanilla JS and CSS with animation. Medium.
                     https://medium.com/@ipenywis/lets-create-an-expandable-search-bar-on-vanilla-js-and-css-with-animation-86be759c8e49

                     MDN Web Docs. (u.a.). Window: setTimeout() method. Mozilla.
                     https://developer.mozilla.org/en-US/docs/Web/API/Window/setTimeout
                     
                     
 */

// Otsib lehelt otsinguvälja (input), mille placeholderit hakatakse muutma
const input = document.querySelector(".search-bar input");

// Algne placeholder-tekst, mida näidatakse tavaolekus
const algne = "Mida soovid soodsamalt leida?";

// Soovitused, mis vahelduvad placeholderina
const soovitused = ["Telefon", "Arvuti", "Kõrvaklapid", "Tolmuimeja"];

// Ajad millisekundites
const PAUS_ALGSE_TEKSTIGA = 4500; // kui kaua näidatakse algset teksti enne soovitusi
const SOOVITUSE_KESTUS = 2500;    // kui kaua näidatakse iga soovitust
const HALVENEMINE = 800;          // teksti hajumise/ilmumise kestus


// ABIFUNKTSIOONID

// Ootefunktsioon: peatab koodi töö antud arvu millisekundiks.
const oota = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// Vahetab placeholder-teksti sujuvalt uue vastu
async function vaheta(tekst) {
  // 1) Lisab klassi "peidus", mille peale CSS muudab placeholderi läbipaistvaks (hajub)
  input.classList.add("peidus");
  await oota(HALVENEMINE);
  // 2) Vahetab teksti ära, kui seda ei näe
  input.placeholder = tekst;
  // 3) Eemaldab klassi, mille peale uus tekst ilmub sujuvalt nähtavale
  input.classList.remove("peidus");
  await oota(HALVENEMINE);
}

// Kontrollib, kas kasutaja kasutab otsinguvälja.
// Tõene, kui väli on valitud (fookuses) või sinna on midagi kirjutatud.
function kasutajaTegutseb() {
  return document.activeElement === input || input.value !== "";
}

// PEAFUNKTSIOONID

async function kaivita() {
  // Alustuseks näitab algset teksti
  input.placeholder = algne;

  // Lõputu tsükkel: kordab kogu animatsiooni igavesti
  while (true) {
    // Ootab enne soovituste näitamist
    await oota(PAUS_ALGSE_TEKSTIGA);

    // Käib soovitused ükshaaval läbi
    for (const s of soovitused) {
      // Kui kasutaja hakkas välja kasutama, katkestab soovituste näitamise
      if (kasutajaTegutseb()) break;
      await vaheta(s);                // näitab soovitust
      await oota(SOOVITUSE_KESTUS);   // hoiab seda mõnda aega nähtaval
    }

    // Tsükli lõpus taastab algse teksti
    if (!kasutajaTegutseb()) {
      // Kasutaja ei tegutse: vahetab sujuvalt algse teksti tagasi
      await vaheta(algne);
    } else {
      // Kasutaja tegutseb: taastab algse teksti kohe, ilma animatsioonita
      input.placeholder = algne;
    }
  }
}


// SÜNDMUSEKUULAJAD JA KÄIVITAMINE
// Kui kasutaja klõpsab väljale, peatab hajumise ja taastab algse teksti kohe
input.addEventListener("focus", () => {
  input.classList.remove("peidus");
  input.placeholder = algne;
});

// Käivitab animatsiooni lehe laadimisel
kaivita();
