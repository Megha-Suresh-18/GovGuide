// GovGuide – ProofPath Client-Side Interactions

document.addEventListener("DOMContentLoaded", () => {
    // 1. Conditional Disability Percentage field on Profile Page
    const disabilitySelect = document.getElementById("disability_status");
    const disabilityPctGroup = document.getElementById("disability_pct_group");
    if (disabilitySelect && disabilityPctGroup) {
        const toggleDisabilityPct = () => {
            disabilityPctGroup.style.display = disabilitySelect.value === "yes" ? "block" : "none";
        };
        toggleDisabilityPct();
        disabilitySelect.addEventListener("change", toggleDisabilityPct);
    }

    // 2. Dashboard Filtering by Status & Search
    const filterButtons = document.querySelectorAll("[data-status-filter]");
    const searchInput = document.getElementById("dashboard-search");
    const schemeCards = document.querySelectorAll(".scheme-eval-card");

    const applyDashboardFilters = () => {
        if (!schemeCards.length) return;
        const activeBtn = document.querySelector("[data-status-filter].active");
        const statusFilter = activeBtn ? activeBtn.getAttribute("data-status-filter") : "all";
        const query = searchInput ? searchInput.value.trim().toLowerCase() : "";

        schemeCards.forEach((card) => {
            const cardStatus = card.getAttribute("data-overall-status") || "";
            const cardText = card.textContent.toLowerCase();
            const matchesStatus = statusFilter === "all" || cardStatus === statusFilter;
            const matchesQuery = !query || cardText.includes(query);
            card.style.display = matchesStatus && matchesQuery ? "" : "none";
        });
    };

    filterButtons.forEach((btn) => {
        btn.addEventListener("click", () => {
            filterButtons.forEach((b) => b.classList.remove("active"));
            btn.classList.add("active");
            applyDashboardFilters();
        });
    });

    if (searchInput) {
        searchInput.addEventListener("input", applyDashboardFilters);
    }

    // 3. Application Readiness Checklist Persistence
    const checklistInputs = document.querySelectorAll(".checklist-toggle");
    const updateChecklistProgress = () => {
        const bar = document.getElementById("checklist-progress-bar");
        const label = document.getElementById("checklist-progress-label");
        if (!bar || !checklistInputs.length) return;
        const checked = Array.from(checklistInputs).filter((el) => el.checked).length;
        const pct = Math.round((checked / checklistInputs.length) * 100);
        bar.style.width = `${pct}%`;
        bar.setAttribute("aria-valuenow", String(pct));
        if (label) {
            label.textContent = `${checked} of ${checklistInputs.length} items prepared (${pct}%)`;
        }
    };

    if (checklistInputs.length) {
        updateChecklistProgress();
        checklistInputs.forEach((checkbox) => {
            checkbox.addEventListener("change", async () => {
                updateChecklistProgress();
                try {
                    await fetch("/api/checklist/toggle", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({
                            scheme_id: checkbox.dataset.schemeId,
                            item_key: checkbox.dataset.itemKey,
                            is_checked: checkbox.checked,
                        }),
                    });
                } catch (err) {
                    console.error("Failed to save checklist state:", err);
                }
            });
        });
    }

    // 4. Multilingual AI Assistant Chat Interface
    const chatForm = document.getElementById("chat-form");
    const chatWindow = document.getElementById("chat-window");
    const chatInput = document.getElementById("chat-question");
    const chatLang = document.getElementById("chat-language");
    const chatScheme = document.getElementById("chat-scheme");
    const citationsBox = document.getElementById("chat-citations");
    const starterBtns = document.querySelectorAll(".starter-question");

    const appendBubble = (text, isUser) => {
        if (!chatWindow) return;
        const div = document.createElement("div");
        div.className = `chat-bubble ${isUser ? "chat-bubble-user" : "chat-bubble-bot"}`;
        div.textContent = text;
        chatWindow.appendChild(div);
        chatWindow.scrollTop = chatWindow.scrollHeight;
    };

    const renderCitations = (citations) => {
        if (!citationsBox) return;
        if (!citations || !citations.length) {
            citationsBox.innerHTML = `<p class="text-muted small mb-0">No matching document excerpts retrieved.</p>`;
            return;
        }
        citationsBox.innerHTML = citations
            .map(
                (c, i) => `
            <div class="border rounded p-2 mb-2 bg-white">
                <div class="d-flex justify-content-between align-items-start gap-2">
                    <strong class="small text-primary">${i + 1}. ${escapeHtml(c.scheme_name)}</strong>
                    <span class="badge text-bg-light border">PDF p.${escapeHtml(String(c.page_number))}</span>
                </div>
                <div class="text-muted" style="font-size: 0.75rem;">
                    ${escapeHtml(c.pdf_filename)} · ${escapeHtml(c.section_heading || "")}
                </div>
                <div class="quote-box mt-1" style="font-size: 0.8rem;">${escapeHtml(c.excerpt)}</div>
            </div>`
            )
            .join("");
    };

    const escapeHtml = (str) =>
        String(str)
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;")
            .replaceAll('"', "&quot;");

    const submitChat = async (questionText) => {
        const q = questionText.trim();
        if (!q || !chatForm) return;
        appendBubble(q, true);
        if (chatInput) chatInput.value = "";

        const loadingDiv = document.createElement("div");
        loadingDiv.className = "chat-bubble chat-bubble-bot text-muted fst-italic";
        loadingDiv.textContent = "Searching verified scheme passages via FAISS...";
        chatWindow.appendChild(loadingDiv);
        chatWindow.scrollTop = chatWindow.scrollHeight;

        try {
            const resp = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    question: q,
                    language: chatLang ? chatLang.value : "en",
                    scheme_id: chatScheme ? chatScheme.value : "",
                }),
            });
            const data = await resp.json();
            loadingDiv.remove();
            appendBubble(data.answer || "No answer returned.", false);
            renderCitations(data.citations || []);
        } catch (err) {
            loadingDiv.remove();
            appendBubble("Unable to reach the assistant endpoint. Please try again.", false);
        }
    };

    if (chatForm) {
        chatForm.addEventListener("submit", (e) => {
            e.preventDefault();
            submitChat(chatInput.value);
        });
    }

    starterBtns.forEach((btn) => {
        btn.addEventListener("click", () => {
            if (btn.dataset.lang && chatLang) {
                chatLang.value = btn.dataset.lang;
            }
            submitChat(btn.dataset.question || btn.textContent);
        });
    });
});
