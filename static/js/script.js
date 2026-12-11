

document.addEventListener("DOMContentLoaded", () => {
    const resumeForm = document.getElementById("resumeForm");
    const resumeInput = document.getElementById("resume");
    const jobDescription = document.getElementById("jobDescription");
    const analyzeButton = document.getElementById("analyzeButton");
    const formStatus = document.getElementById("formStatus");
    const dropZone = document.getElementById("dropZone");
    const fileName = document.getElementById("fileName");
    const charCount = document.getElementById("charCount");

    let skillsChart = null;

    // Display the selected PDF file name
    function updateFileName(file) {
        if (!file) {
            fileName.textContent = "";
            return;
        }

        fileName.textContent = `Selected file: ${file.name}`;
    }

    resumeInput.addEventListener("change", () => {
        updateFileName(resumeInput.files[0]);
        formStatus.textContent = "";
        formStatus.className = "form-status";
    });

    // Drag-and-drop PDF upload
    if (dropZone) {
        dropZone.addEventListener("dragover", (event) => {
            event.preventDefault();
            dropZone.classList.add("drag-over");
        });

        dropZone.addEventListener("dragleave", () => {
            dropZone.classList.remove("drag-over");
        });

        dropZone.addEventListener("drop", (event) => {
            event.preventDefault();
            dropZone.classList.remove("drag-over");

            const file = event.dataTransfer.files[0];

            if (!file) return;

            if (!file.name.toLowerCase().endsWith(".pdf")) {
                showStatus("Please select a PDF file.", true);
                return;
            }

            if (file.size > 5 * 1024 * 1024) {
                showStatus("The PDF must be smaller than 5 MB.", true);
                return;
            }

            const transfer = new DataTransfer();
            transfer.items.add(file);
            resumeInput.files = transfer.files;

            updateFileName(file);
            showStatus("PDF selected successfully.", false);
        });
    }

    // Job description character counter
    function updateCharacterCount() {
        if (charCount) {
            charCount.textContent = jobDescription.value.length;
        }
    }

    jobDescription.addEventListener("input", updateCharacterCount);
    updateCharacterCount();

    // Display status messages
    function showStatus(message, isError = false) {
        formStatus.textContent = message;
        formStatus.className = isError
            ? "form-status error"
            : "form-status";
    }

    // Safely display text received from the backend
    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, (character) => {
            const entities = {
                "&": "&amp;",
                "<": "&lt;",
                ">": "&gt;",
                '"': "&quot;",
                "'": "&#39;"
            };

            return entities[character];
        });
    }

    // Render skill tags
    function renderSkills(elementId, skills, className) {
        const container = document.getElementById(elementId);

        if (!container) return;

        container.innerHTML = "";

        if (!skills || skills.length === 0) {
            container.innerHTML = "<span>No skills found.</span>";
            return;
        }

        skills.forEach((skill) => {
            const tag = document.createElement("span");
            tag.className = `skill-tag ${className}`;
            tag.textContent = skill;
            container.appendChild(tag);
        });
    }

    // Render improvement suggestions
    function renderSuggestions(suggestions) {
        const container = document.getElementById("suggestions");

        if (!container) return;

        container.innerHTML = "";

        if (!suggestions || suggestions.length === 0) {
            container.innerHTML =
                "<p>Your resume is ready for further review.</p>";
            return;
        }

        suggestions.forEach((suggestion) => {
            const item = document.createElement("div");
            item.className = "suggestion-item";
            item.textContent = suggestion;
            container.appendChild(item);
        });
    }

    // Display match score
    function renderScore(data) {
        const score = Number(data.match_score) || 0;
        const scoreValue = document.getElementById("scoreValue");
        const scoreRing = document.getElementById("scoreRing");
        const scoreTitle = document.getElementById("scoreTitle");
        const scoreSummary = document.getElementById("scoreSummary");
        const scoreNote = document.getElementById("scoreNote");

        if (scoreValue) {
            scoreValue.textContent = `${score}%`;
        }

        if (scoreRing) {
            scoreRing.style.setProperty("--score", `${score * 3.6}deg`);
        }

        if (scoreTitle) {
            if (score >= 75) {
                scoreTitle.textContent = "Strong keyword match";
            } else if (score >= 45) {
                scoreTitle.textContent = "Moderate keyword match";
            } else {
                scoreTitle.textContent = "Room for improvement";
            }
        }

        if (scoreSummary) {
            scoreSummary.textContent =
                `${(data.matched_skills || []).length} matching skills found.`;
        }

        if (scoreNote) {
            scoreNote.textContent =
                data.score_note ||
                "This score compares detected skills. It does not predict hiring success.";
        }
    }

    // Create or update the skills chart
    function renderChart(matchedCount, missingCount) {
        const canvas = document.getElementById("skillsChart");

        if (!canvas || typeof Chart === "undefined") return;

        if (skillsChart) {
            skillsChart.destroy();
        }

        skillsChart = new Chart(canvas, {
            type: "doughnut",
            data: {
                labels: ["Matched skills", "Missing skills"],
                datasets: [{
                    data: [matchedCount, missingCount],
                    backgroundColor: ["#22d3ee", "#8b5cf6"],
                    borderColor: ["#0f172a", "#0f172a"],
                    borderWidth: 3,
                    hoverOffset: 8
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: "70%",
                plugins: {
                    legend: {
                        position: "bottom",
                        labels: {
                            color: "#e2e8f0",
                            padding: 18
                        }
                    }
                }
            }
        });
    }

    // Display analysis results
    function renderResults(data) {
        const emptyMatch = document.getElementById("emptyMatch");
        const matchContent = document.getElementById("matchContent");

        if (emptyMatch) emptyMatch.hidden = true;
        if (matchContent) matchContent.hidden = false;

        renderScore(data);

        renderSkills(
            "matchedSkills",
            data.matched_skills || [],
            "matched"
        );

        renderSkills(
            "missingSkills",
            data.missing_skills || [],
            "missing"
        );

        renderSkills(
            "resumeSkills",
            data.resume_skills || [],
            "matched"
        );

        renderSuggestions(data.suggestions || []);

        const matchedCount = (data.matched_skills || []).length;
        const missingCount = (data.missing_skills || []).length;

        const matchedElement = document.getElementById("matchedCount");
        const missingElement = document.getElementById("missingCount");

        if (matchedElement) matchedElement.textContent = matchedCount;
        if (missingElement) missingElement.textContent = missingCount;

        renderChart(matchedCount, missingCount);

        const downloadReport = document.getElementById("downloadReport");

        if (downloadReport) {
            if (data.report_url) {
                downloadReport.href = data.report_url;
                downloadReport.hidden = false;
            } else {
                downloadReport.hidden = true;
            }
        }

        document.getElementById("matchContent")
            ?.scrollIntoView({ behavior: "smooth", block: "start" });
    }

    // Submit the resume and job description to Flask
    resumeForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const file = resumeInput.files[0];
        const description = jobDescription.value.trim();

        if (!file) {
            showStatus("Please upload your resume PDF.", true);
            return;
        }

        if (!file.name.toLowerCase().endsWith(".pdf")) {
            showStatus("Please upload a valid PDF file.", true);
            return;
        }

        if (file.size > 5 * 1024 * 1024) {
            showStatus("The PDF must be smaller than 5 MB.", true);
            return;
        }

        if (!description) {
            showStatus("Please enter the job description.", true);
            return;
        }

        const originalButtonText = analyzeButton.textContent;
        analyzeButton.disabled = true;
        analyzeButton.textContent = "Analyzing resume...";
        showStatus("Reading your resume and comparing skills...", false);

        try {
            const formData = new FormData(resumeForm);

            const response = await fetch("/analyze", {
                method: "POST",
                body: formData
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "Unable to analyze the resume.");
            }

            renderResults(data);
            showStatus("Analysis completed successfully.", false);

            loadHistory();
        } catch (error) {
            showStatus(
                error.message || "Something went wrong. Please try again.",
                true
            );
        } finally {
            analyzeButton.disabled = false;
            analyzeButton.textContent = originalButtonText;
        }
    });

    // Load previous analyses from the Flask backend
    async function loadHistory() {
        const historyBody = document.getElementById("historyBody");
        const historyCount = document.getElementById("historyCount");

        if (!historyBody) return;

        try {
            const response = await fetch("/history");
            const data = await response.json();

            if (!response.ok) {
                throw new Error("Could not load history.");
            }

            const history = data.history || [];

            if (historyCount) {
                historyCount.textContent = history.length;
            }

            historyBody.innerHTML = "";

            if (history.length === 0) {
                historyBody.innerHTML =
                    '<tr><td colspan="4">No analyses yet.</td></tr>';
                return;
            }

            history.forEach((item) => {
                const row = document.createElement("tr");

                const dateCell = document.createElement("td");
                dateCell.textContent = item.date || "—";

                const titleCell = document.createElement("td");
                titleCell.textContent = item.job_title || "Job analysis";

                const scoreCell = document.createElement("td");
                scoreCell.textContent = `${Number(item.match_score) || 0}%`;
                scoreCell.className = "history-score";

                const reportCell = document.createElement("td");
                const reportLink = document.createElement("a");
                reportLink.href = `/report/${encodeURIComponent(item.id)}`;
                reportLink.textContent = "View report";
                reportLink.className = "report-link";

                reportCell.appendChild(reportLink);
                row.append(dateCell, titleCell, scoreCell, reportCell);
                historyBody.appendChild(row);
            });
        } catch (error) {
            historyBody.innerHTML =
                '<tr><td colspan="4">Unable to load history.</td></tr>';
        }
    }

    // Refresh history when requested
    const refreshHistory = document.getElementById("refreshHistory");

    if (refreshHistory) {
        refreshHistory.addEventListener("click", loadHistory);
    }

    // Load saved history when the page opens
    loadHistory();
});

