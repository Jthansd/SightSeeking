
"""Generate a local visual review dashboard for species photographs."""

import json
from pathlib import Path


TOOLS_DIR = Path(__file__).resolve().parent

CANDIDATES_FILE = TOOLS_DIR / "all_candidates.json"

PILOT_FILE = TOOLS_DIR / "approved_pilot_images.json"

OUTPUT_FILE = TOOLS_DIR / "species_review.html"


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">

<title>SightSeeking - Species Photograph Review</title>

<style>

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #f4f6f3;
    color: #24352a;
}

header {
    background: #234b35;
    color: white;
    padding: 24px;
}

header h1 {
    margin: 0 0 10px;
}

header p {
    margin: 0;
    color: #d9e9dd;
}

.toolbar {
    position: sticky;
    top: 0;
    z-index: 10;
    background: white;
    padding: 18px;
    border-bottom: 1px solid #d5ddd6;
}

.progress-track {
    height: 12px;
    background: #e4e9e4;
    border-radius: 8px;
    overflow: hidden;
    margin: 12px 0;
}

.progress-fill {
    height: 100%;
    background: #32834b;
    transition: width 0.2s;
}

.controls {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
}

button, select {
    padding: 10px 15px;
    border-radius: 6px;
    font-size: 14px;
}

button {
    background: #2e6944;
    color: white;
    border: none;
    cursor: pointer;
}

button:hover {
    background: #214f33;
}

button:disabled {
    opacity: 0.5;
    cursor: not-allowed;
}

select {
    border: 1px solid #b9c8bc;
    background: white;
}

main {
    max-width: 1500px;
    margin: auto;
    padding: 24px;
}

.species-heading {
    margin-bottom: 20px;
}

.species-heading h2 {
    margin-bottom: 6px;
}

.scientific-name {
    font-style: italic;
    color: #65756a;
}

.candidate-grid {
    display: grid;
    grid-template-columns:
        repeat(auto-fill, minmax(280px, 1fr));
    gap: 18px;
}

.candidate {
    background: white;
    border: 2px solid transparent;
    border-radius: 12px;
    overflow: hidden;
    box-shadow: 0 2px 8px #00000010;
}

.candidate.selected {
    border-color: #32834b;
    background: #eef8ef;
}

.candidate img {
    width: 100%;
    height: 220px;
    object-fit: contain;
    background: #e7ebe7;
}

.candidate-content {
    padding: 15px;
    overflow-wrap: anywhere;
}

.candidate-content h3 {
    margin-top: 0;
    font-size: 15px;
}

.metadata {
    font-size: 13px;
    line-height: 1.6;
}

.source-link {
    display: inline-block;
    margin: 12px 0;
    color: #24643c;
}

.approve-button {
    width: 100%;
}

.status {
    padding: 12px;
    background: #e4efe5;
    border-radius: 6px;
    margin: 12px 0;
}

.notice {
    font-size: 13px;
    color: #65756a;
}

</style>
</head>

<body>

<header>
    <h1>SightSeeking - Photograph Review</h1>
    <p>Review and approve one representative photograph per species.</p>
</header>

<section class="toolbar">

    <strong id="progressText"></strong>

    <div class="progress-track">
        <div id="progressFill" class="progress-fill"></div>
    </div>

    <div class="controls">

        <select id="speciesSelect"></select>

        <button id="previousButton">Previous</button>

        <button id="nextButton">Next</button>

        <button id="pendingButton">Next Unapproved</button>

        <button id="exportButton">Export Approvals</button>

    </div>

    <p class="notice">
        Review the original source and license before approving.
        Export your progress regularly.
    </p>

    <p id="storageWarning" class="notice"></p>

</section>

<main>

    <div id="speciesHeading" class="species-heading"></div>

    <div id="candidateGrid" class="candidate-grid"></div>

</main>

<script>

const candidates = __CANDIDATE_DATA__;

const pilotApprovals = __PILOT_DATA__;

const speciesNames = Object.keys(candidates);

const storageKey = "sightseeking-photo-review-v1";

let approved = Object.create(null);

let currentIndex = 0;

for (const candidate of pilotApprovals) {
    approved[candidate.common_name] = candidate;
}

try {

    const saved = JSON.parse(
        localStorage.getItem(storageKey) || "{}"
    );

    for (const name of speciesNames) {

        if (approved[name] || !saved[name]) {
            continue;
        }

        const match = candidates[name].find(
            candidate =>
                candidate.title === saved[name].title
        );

        if (match && saved[name].approved === true) {

            approved[name] = {
                ...match,
                approved: true
            };

        }

    }

} catch (error) {

    document.getElementById("storageWarning").textContent =
        "Browser storage is unavailable. Export progress regularly.";

}


function saveProgress() {

    try {

        localStorage.setItem(
            storageKey,
            JSON.stringify(approved)
        );

    } catch (error) {

        document.getElementById("storageWarning").textContent =
            "Progress could not be saved locally. Export approvals now.";

    }

}


function createElement(tag, className, content) {

    const element = document.createElement(tag);

    if (className) {
        element.className = className;
    }

    if (content !== undefined) {
        element.textContent = content;
    }

    return element;

}


function safeUrl(value, allowedHosts) {

    try {

        const url = new URL(value);

        if (
            url.protocol === "https:" &&
            allowedHosts.includes(url.hostname)
        ) {
            return url.href;
        }

    } catch (error) {
        return null;
    }

    return null;

}


function updateProgress() {

    const count = Object.keys(approved).length;

    const total = speciesNames.length;

    document.getElementById("progressText").textContent =
        `${count}/${total} species approved`;

    document.getElementById("progressFill").style.width =
        `${count / total * 100}%`;

    const select = document.getElementById("speciesSelect");

    select.replaceChildren();

    speciesNames.forEach((name, index) => {

        const option = document.createElement("option");

        option.value = index;

        option.textContent =
            `${approved[name] ? "[Approved]" : "[Pending]"} ${name}`;

        select.appendChild(option);

    });

    select.value = currentIndex;

}


function approveCandidate(candidate) {

    const confirmed = window.confirm(
        `Approve photograph for ${candidate.common_name}?\\n\\n` +
        "Confirm that you reviewed the photograph, " +
        "species accuracy, original source, and license."
    );

    if (!confirmed) {
        return;
    }

    approved[candidate.common_name] = {
        ...candidate,
        approved: true
    };

    saveProgress();

    renderSpecies();

}


function renderSpecies() {

    const name = speciesNames[currentIndex];

    const records = candidates[name];

    const heading = document.getElementById("speciesHeading");

    const grid = document.getElementById("candidateGrid");

    heading.replaceChildren();

    grid.replaceChildren();

    heading.appendChild(
        createElement("h2", "", name)
    );

    heading.appendChild(
        createElement(
            "p",
            "scientific-name",
            records[0]?.scientific_name || ""
        )
    );

    heading.appendChild(
        createElement(
            "p",
            "",
            `${records.length} available candidates`
        )
    );

    if (approved[name]) {

        heading.appendChild(
            createElement(
                "div",
                "status",
                `Approved: ${approved[name].title}`
            )
        );

    }

    records.forEach((candidate, index) => {

        const selected =
            approved[name]?.title === candidate.title;

        const card = createElement(
            "article",
            selected ? "candidate selected" : "candidate"
        );

        const image = document.createElement("img");

        image.alt = `Candidate photograph of ${name}`;

        image.loading = "lazy";

        image.referrerPolicy = "no-referrer";

        const imageUrl = safeUrl(
            candidate.thumbnail_url || candidate.image_url,
            ["upload.wikimedia.org", "thumb.wikimedia.org"]
        );

        if (imageUrl) {
            image.src = imageUrl;
        }

        image.addEventListener("error", () => {

            const message = createElement(
                "p",
                "notice",
                "Preview unavailable. Open the original source."
            );

            image.replaceWith(message);

        });

        card.appendChild(image);

        const content = createElement(
            "div",
            "candidate-content"
        );

        content.appendChild(
            createElement(
                "h3",
                "",
                `Candidate ${index + 1}: ${candidate.title}`
            )
        );

        content.appendChild(
            createElement(
                "p",
                "metadata",
                `Photographer: ${candidate.photographer}`
            )
        );

        content.appendChild(
            createElement(
                "p",
                "metadata",
                `License: ${candidate.license}`
            )
        );

        content.appendChild(
            createElement(
                "p",
                "metadata",
                `Dimensions: ${candidate.width} × ${candidate.height}`
            )
        );

        const sourceUrl = safeUrl(
            candidate.source_url,
            ["commons.wikimedia.org"]
        );

        if (sourceUrl) {

            const link = createElement(
                "a",
                "source-link",
                "Review original source and license"
            );

            link.href = sourceUrl;

            link.target = "_blank";

            link.rel = "noopener noreferrer";

            content.appendChild(link);

        }

        const button = createElement(
            "button",
            "approve-button",
            selected ? "Approved" : "Approve Photograph"
        );

        const isPilot = pilotApprovals.some(
            item => item.common_name === name
        );

        button.disabled =
            selected || isPilot || !sourceUrl;

        button.addEventListener(
            "click",
            () => approveCandidate(candidate)
        );

        content.appendChild(button);

        card.appendChild(content);

        grid.appendChild(card);

    });

    document.getElementById("previousButton").disabled =
        currentIndex === 0;

    document.getElementById("nextButton").disabled =
        currentIndex === speciesNames.length - 1;

    updateProgress();

}


function navigateTo(index) {

    currentIndex = Math.max(
        0,
        Math.min(index, speciesNames.length - 1)
    );

    renderSpecies();

    window.scrollTo(0, 0);

}


document.getElementById("speciesSelect")
    .addEventListener("change", event => {

        navigateTo(Number(event.target.value));

    });


document.getElementById("previousButton")
    .addEventListener("click", () => {

        navigateTo(currentIndex - 1);

    });


document.getElementById("nextButton")
    .addEventListener("click", () => {

        navigateTo(currentIndex + 1);

    });


document.getElementById("pendingButton")
    .addEventListener("click", () => {

        const index = speciesNames.findIndex(
            name => !approved[name]
        );

        if (index === -1) {

            alert("All species have been approved.");

            return;

        }

        navigateTo(index);

    });


document.getElementById("exportButton")
    .addEventListener("click", () => {

        const records = speciesNames
            .filter(name => approved[name])
            .map(name => approved[name]);

        const blob = new Blob(
            [JSON.stringify(records, null, 2)],
            {type: "application/json"}
        );

        const url = URL.createObjectURL(blob);

        const link = document.createElement("a");

        link.href = url;

        link.download = "approved_species_images.json";

        link.click();

        URL.revokeObjectURL(url);

    });


const firstPending = speciesNames.findIndex(
    name => !approved[name]
);

currentIndex = firstPending === -1 ? 0 : firstPending;

renderSpecies();

</script>

</body>
</html>
"""


def safe_json(data):
    """Serialize data safely for an embedded script."""

    return json.dumps(
        data,
        ensure_ascii=True,
    ).replace("<", "\\u003c").replace(
        ">", "\\u003e"
    ).replace("&", "\\u0026")


def main():

    candidates = json.loads(
        CANDIDATES_FILE.read_text(encoding="utf-8")
    )

    pilot = json.loads(
        PILOT_FILE.read_text(encoding="utf-8")
    )

    if len(candidates) != 40:
        raise RuntimeError("Expected 40 reference species.")

    if len(pilot) != 3:
        raise RuntimeError("Expected three pilot approvals.")

    if any(
        item.get("approved") is not True
        or item["common_name"] not in candidates
        for item in pilot
    ):
        raise RuntimeError("Invalid pilot approval records.")

    html = HTML_TEMPLATE.replace(
        "__CANDIDATE_DATA__",
        safe_json(candidates),
    ).replace(
        "__PILOT_DATA__",
        safe_json(pilot),
    )

    OUTPUT_FILE.write_text(
        html,
        encoding="utf-8",
    )

    print("=" * 65)
    print("SightSeeking - Photograph Review Dashboard")
    print("=" * 65)

    print(f"Reference species: {len(candidates)}")

    print(
        f"Photograph candidates: "
        f"{sum(len(items) for items in candidates.values())}"
    )

    print(f"Existing approvals: {len(pilot)}")

    print(f"Dashboard created: {OUTPUT_FILE}")

    print("No application or database changes were made.")


if __name__ == "__main__":
    main()
