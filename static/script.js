let currentUrl = "";

// Információk lekérése a backendtől
async function getInfo() {
    const urlInput = document.getElementById('urlInput');
    const url = urlInput.value.trim();

    if (!url) { alert("Kérlek illessz be egy YouTube linket!"); return; }

    // UI frissítése: loader be, eredmények ki
    document.getElementById('loader').classList.remove('hidden');
    document.getElementById('results').classList.add('hidden');
    currentUrl = url;

    try {
        const response = await fetch('/api/info', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url: url })
        });
        
        const data = await response.json();
        document.getElementById('loader').classList.add('hidden');

        if (data.error) {
            alert(data.error);
            return;
        }

        // --- Adatok megjelenítése ---
        document.getElementById('thumb').src = data.thumbnail;
        document.getElementById('videoTitle').textContent = data.title;
        document.getElementById('videoDuration').textContent = data.duration;
        
        // MP4 lista feltöltése
        const select = document.getElementById('qualitySelect');
        select.innerHTML = ''; // Előző lista törlése
        
        data.videos.forEach(video => {
            const option = document.createElement('option');
            option.value = video.format_id; // Ez a fontos ID a backendnek
            option.textContent = video.label; // Ez amit a felhasználó lát (pl. 1080p HD)
            select.appendChild(option);
        });

        // Eredmények megjelenítése
        document.getElementById('results').classList.remove('hidden');

    } catch (err) {
        document.getElementById('loader').classList.add('hidden');
        alert("Hiba történt a szerverrel való kommunikációban.");
        console.error(err);
    }
}

// Letöltés indítása
function startDownload(type) {
    if (!currentUrl) return;

    let downloadUrl = `/download?url=${encodeURIComponent(currentUrl)}&type=${type}`;
    
    // Ha MP4, kell a kiválasztott minőség ID-ja is
    if (type === 'mp4') {
        const videoId = document.getElementById('qualitySelect').value;
        downloadUrl += `&video_id=${videoId}`;
    }

    // Letöltés indítása új ablakban
    window.open(downloadUrl, '_blank');
}

// Fülek kezelése (MP4/MP3 váltás)
function openTab(evt, tabName) {
    const tabContents = document.getElementsByClassName("tab-content");
    for (let i = 0; i < tabContents.length; i++) {
        tabContents[i].classList.remove("active-content");
    }
    
    const tabLinks = document.getElementsByClassName("tab-link");
    for (let i = 0; i < tabLinks.length; i++) {
        tabLinks[i].classList.remove("active");
    }
    
    document.getElementById(tabName).classList.add("active-content");
    evt.currentTarget.classList.add("active");
}