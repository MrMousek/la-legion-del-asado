// Obtener parámetros de la URL
const params = new URLSearchParams(window.location.search);
const id = params.get("id");
const categoria = params.get("categoria");

let archivo = "";
if (categoria === "noticia") archivo = "../data/noticias.json";
if (categoria === "guia") archivo = "../data/guias.json";
if (categoria === "weekly") archivo = "../data/weekly.json";

const details = document.getElementById("details");

if (details) {
    details.addEventListener("click", (e) => {
        if (!e.target.classList.contains("like-btn")) return;
        const section = e.target.closest(".like-section");
        if (!section) return;
        const itemId = section.dataset.id;
        const likeKey = `likes_${itemId}`;
        const userLikedKey = `userLiked_${itemId}`;
        if (localStorage.getItem(userLikedKey)) return;
        const current = (parseInt(localStorage.getItem(likeKey), 10) || 0) + 1;
        localStorage.setItem(likeKey, current);
        localStorage.setItem(userLikedKey, "true");
        section.querySelector(".like-count").textContent = current;
    });
}

fetch(archivo)
    .then(res => {
        if (!res.ok) throw new Error("No se pudo cargar el contenido");
        return res.json();
    })
    .then(items => {
        const item = items.find(i => i.id === id);
        if (!item) {
            details.innerHTML = "<p>Contenido no encontrado</p>";
            return;
        }

        details.innerHTML = `
            <h1>${item.titulo}</h1>
            <em>${new Date(item.fecha).toLocaleDateString("es-AR", { day: "numeric", month: "long", year: "numeric" })}</em>
            <img class="detail-cover" src="${item.imagen}" alt="${item.titulo}">
            <div class="like-section" data-id="${item.id}">
                <button class="like-btn" type="button" aria-label="Me gusta">❤️</button>
                <span class="like-count">${localStorage.getItem(`likes_${item.id}`) || 0}</span>
            </div>
        `;

        if (categoria === "weekly") {
            let weeklyContent = `<p><strong>${item.texto}</strong></p>`;
            if (item.afijos?.length) {
                weeklyContent += "<h2>Afijos de la semana</h2><div class='afijos-container'>";
                item.afijos.forEach(afijo => {
                    weeklyContent += `<div class="afijo-item"><img src="${afijo.icono}" alt="${afijo.nombre}"><h3>${afijo.nombre}</h3><p>${afijo.descripcion}</p></div>`;
                });
                weeklyContent += "</div>";
            }
            if (item.mapas?.length) {
                weeklyContent += "<h2>Mazmorras de esta season</h2><ul class='mapas-list'>";
                item.mapas.forEach(mapa => weeklyContent += `<li>${mapa}</li>`);
                weeklyContent += "</ul>";
            }
            details.insertAdjacentHTML("beforeend", weeklyContent);
        } else if (Array.isArray(item.contenido)) {
            item.contenido.forEach(bloque => {
                let html = "";
                switch (bloque.tipo) {
                    case "parrafo": html = `<p>${bloque.texto}</p>`; break;
                    case "subtitulo": html = `<h2>${bloque.texto}</h2>`; break;
                    case "lista": html = `<ul>${bloque.items.map(i => `<li>${i}</li>`).join("")}</ul>`; break;
                    case "blockquote": html = `<blockquote>${bloque.texto}</blockquote>`; break;
                    case "link": html = `<p class="source-link"><a href="${bloque.url}" target="_blank" rel="noopener noreferrer">${bloque.texto}</a></p>`; break;
                    case "dato_destacado": html = `<aside class="news-highlight"><span>${bloque.etiqueta}</span><p>${bloque.texto}</p></aside>`; break;
                    case "class_changes":
                        html = `<section class="class-change-card class-${bloque.key}" style="--class-color:${bloque.color}">
                            <h3>${bloque.clase}</h3>
                            ${bloque.notas?.map(n => `<p class="developer-note">${n}</p>`).join("") || ""}
                            <ul>${bloque.cambios.map(c => `<li>${c}</li>`).join("")}</ul>
                        </section>`;
                        break;
                    case "credito": html = `<p class="article-credit">${bloque.texto}</p>`; break;
                }
                if (html) details.insertAdjacentHTML("beforeend", html);
            });
        } else {
            details.insertAdjacentHTML("beforeend", `<p>${item.texto}</p>`);
        }

        // Sincroniza el contador remoto una sola vez, sin registrar listeners repetidos.
        const likeSection = details.querySelector(".like-section");
        if (likeSection) {
            fetch(`/.netlify/functions/getLikes?slug=${encodeURIComponent(item.id)}`)
                .then(res => res.ok ? res.json() : null)
                .then(data => { if (data && Number.isFinite(Number(data.likes))) likeSection.querySelector(".like-count").textContent = data.likes; })
                .catch(() => {});
        }
    })
    .catch(err => {
        console.error("Error cargando details:", err);
        if (details) details.innerHTML = "<p>Error al cargar el contenido. Intenta más tarde.</p>";
    });
