const $ = (s) => document.querySelector(s);
const formulaire = $("#formulaire");
let profil = null;

// Empêche le texte du CV ou du LLM d'être interprété comme du HTML
const echapper = (v) => String(v).replace(/[&<>"']/g,
  (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const puces = (liste, classe = "") =>
  `<ul class="puces">${liste.map((x) => `<li class="${classe}">${echapper(x)}</li>`).join("")}</ul>`;
const mettreEnForme = (texte) => echapper(texte)
  .replace(/^#{1,4} (.*)$/gm, "<strong>$1</strong>")
  .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
  .split(/\n{2,}/).map((p) => `<p>${p.replace(/\n/g, "<br>")}</p>`).join("");

function message(texte, erreur = false) {
  $("#message").textContent = texte;
  $("#message").className = erreur ? "erreur" : "";
}

function carte(r) {
  const o = r.offre;
  const demandees = [...o.competences_obligatoires, ...o.competences_souhaitees];
  const a = (c) => profil.competences.includes(c);
  const besoin = r.manquantes.length || profil.experience < o.experience_min_annees;
  return `<article class="offre" data-id="${echapper(o.id)}">
    <div class="entete">
      <div><h3>${echapper(o.titre)}</h3><p>${echapper(o.entreprise)}, ${echapper(o.ville)}</p></div>
      <div class="score" title="Score d'adéquation">${Math.round(r.score * 100)} %</div>
    </div>
    <div class="jauge" aria-hidden="true">${demandees.map((c) => `<i class="${a(c) ? "" : "non"}"></i>`).join("")}</div>
    <p>${echapper(o.description)}</p>
    <ul class="puces">${demandees.map((c) =>
      `<li class="${a(c) ? "oui" : "non"}">${echapper(c)}${a(c) ? "" : " (à acquérir)"}</li>`).join("")}</ul>
    ${besoin ? `<div class="actions">
      <button type="button" data-action="conseils">Obtenir des conseils</button>
      ${r.manquantes.length ? '<button type="button" data-action="plan">Créer mon plan d\'apprentissage</button>' : ""}
    </div><div class="reponse" hidden></div>` : ""}
  </article>`;
}

function afficher(d) {
  profil = d.profil;
  $("#profil").innerHTML = `<h2>Votre profil</h2>
    <p>${profil.experience} an(s) d'expérience, ${profil.formation ? "Bac+" + profil.formation : "niveau d'études non détecté"}</p>
    ${profil.competences.length ? puces(profil.competences, "oui") : "<p>Aucune compétence reconnue dans ce CV.</p>"}`;

  $("#offres").innerHTML = [["compatible", "Offres compatibles"], ["accessible", "Accessibles avec un effort"]]
    .map(([cle, titre]) => {
      const liste = d.offres.filter((r) => r.categorie === cle).slice(0, 5);
      return `<h2>${titre}</h2>` + (liste.map(carte).join("") ||
        "<p>Aucune offre ici. Essayez un autre domaine.</p>");
    }).join("");

  const max = Math.max(1, ...d.statistiques.map((s) => s["Dans votre CV"] + s["À acquérir"]));
  $("#stats").innerHTML = "<h2>Les plus citées dans les offres</h2><p>Vert : dans votre CV. Orange : à acquérir.</p>" +
    d.statistiques.map((s) => {
      const n = s["Dans votre CV"] + s["À acquérir"];
      return `<div class="barre"><span>${echapper(s.competence)}</span><span><div class="${s["À acquérir"] ? "non" : ""}" style="width:${(n / max) * 100}%"></div></span><span>${n}</span></div>`;
    }).join("");

  const t = d.tokenisation;
  $("#tokens").innerHTML = `<h2>Tokenisation de l'extrait</h2><p>${echapper(t.extrait)}</p>
    <h3>Mots (spaCy)</h3>${puces(t.mots)}<h3>Lemmes</h3>${puces(t.lemmes)}
    <h3>Sous-mots (E5)</h3>${puces(t.sous_mots)}
    <h3>Entités reconnues</h3>${puces(t.entites.map(([e, l]) => `${e} : ${l}`))}
    <p>Le CV complet compte ${t.total} tokens.</p>`;
  $("#resultats").hidden = false;
}

async function appeler(url, options) {
  const reponse = await fetch(url, options);
  const donnees = await reponse.json().catch(() => ({ erreur: "Le serveur n'a pas pu traiter la demande." }));
  if (!reponse.ok) throw new Error(donnees.erreur);
  return donnees;
}

formulaire.addEventListener("submit", async (e) => {
  e.preventDefault();
  const bouton = formulaire.querySelector(".principal");
  bouton.disabled = true;
  $("#resultats").hidden = true;
  message("Analyse en cours...");
  try {
    afficher(await appeler("/api/analyser", { method: "POST", body: new FormData(formulaire) }));
    message("Analyse terminée.");
  } catch (erreur) {
    message(erreur.message, true);
  }
  bouton.disabled = false;
});

$("#cv").addEventListener("change", (e) => {
  $("#nom-fichier").textContent = e.target.files[0]?.name || "Déposez votre CV";
});

document.querySelector("nav").addEventListener("click", (e) => {
  const vue = e.target.dataset.vue;
  if (!vue) return;
  document.querySelectorAll("nav button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.vue === vue));
  document.querySelectorAll(".vue").forEach((v) => (v.hidden = v.id !== vue));
});

$("#offres").addEventListener("click", async (e) => {
  const action = e.target.dataset.action;
  if (!action) return;
  const article = e.target.closest("article");
  const zone = article.querySelector(".reponse");
  e.target.disabled = true;
  zone.hidden = false;
  zone.textContent = "Rédaction en cours...";
  try {
    const d = await appeler("/api/conseils", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: article.dataset.id, action, profil }),
    });
    zone.innerHTML = mettreEnForme(d.texte);
  } catch (erreur) {
    zone.textContent = erreur.message;
  }
  e.target.disabled = false;
});