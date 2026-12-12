(() => {
    document.addEventListener("DOMContentLoaded", async () => {

        const token = sessionStorage.getItem("authToken");

        if (!token) {
            window.location.href = "/login/";
            return;
        }

        // Kontrollimi i administratorit
        try {
            const adminResponse = await fetch("/api/admin-check/", {
                method: "GET",
                headers: {
                    "Authorization": `Token ${token}`,
                    "Content-Type": "application/json"
                }
            });

            if (!adminResponse.ok) {
                throw new Error("Nuk keni qasje si administrator.");
            }

            const adminData = await adminResponse.json();

            const usernameElement =
                document.getElementById("admin-username");

            if (usernameElement) {
                usernameElement.textContent = adminData.username;
            }

        } catch (error) {
            console.error("Gabim gjatë kontrollimit të administratorit:", error);
            window.location.href = "/login/";
            return;
        }

        // Marrja e statistikave nga Django
        try {
            const response = await fetch("/admin/statistics/data/", {
                method: "GET",
                headers: {
                    "Authorization": `Token ${token}`,
                    "Content-Type": "application/json"
                }
            });

            if (!response.ok) {
                throw new Error("Statistikat nuk mund të ngarkohen.");
            }

            const data = await response.json();

            // SHFAQJA E STATISTIKAVE
            document.getElementById("stat-total-reservations").textContent =
                data.summary.total_reservations;

            document.getElementById("stat-confirmed-reservations").textContent =
                data.summary.confirmed_reservations;

            document.getElementById("stat-available-spaces").textContent =
                data.summary.available_spaces;

            document.getElementById("stat-total-revenue").textContent =
                new Intl.NumberFormat("sq-AL", {
                    style: "currency",
                    currency: "EUR"
                }).format(data.summary.total_revenue);


            // GRAFIKU 1: REZERVIMET SIPAS MUAJVE
            new Chart(document.getElementById("reservations-chart"), {
                type: "bar",
                data: {
                    labels: data.reservations_chart.map(item => item.month),
                    datasets: [{
                        label: "Rezervimet",
                        data: data.reservations_chart.map(item => item.total),
                        backgroundColor: "#4f8df7",
                        borderRadius: 6
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: false
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: {
                                precision: 0
                            }
                        }
                    }
                }
            });


            // GRAFIKU 2: TE ARDHURAT MUJORE
            new Chart(document.getElementById("revenue-chart"), {
                type: "line",
                data: {
                    labels: data.revenue_chart.map(item => item.month),
                    datasets: [{
                        label: "Të ardhurat (€)",
                        data: data.revenue_chart.map(item => item.total),
                        borderColor: "#16a085",
                        backgroundColor: "rgba(22, 160, 133, 0.15)",
                        fill: true,
                        tension: 0.35
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    }
                }
            });


            // GRAFIKU 3: STATUSI I REZERVIMEVE
            new Chart(document.getElementById("reservation-status-chart"), {
                type: "doughnut",
                data: {
                    labels: data.reservation_status_chart.map(item => item.status),
                    datasets: [{
                        data: data.reservation_status_chart.map(item => item.total),
                        backgroundColor: [
                            "#f4b942",
                            "#3498db",
                            "#2ecc71",
                            "#e74c3c"
                        ],
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false
                }
            });


            // GRAFIKU 4: REZERVIMET SIPAS PARKINGJEVE
            new Chart(document.getElementById("parking-chart"), {
                type: "bar",
                data: {
                    labels: data.parking_chart.map(item => item.name),
                    datasets: [{
                        label: "Rezervimet",
                        data: data.parking_chart.map(item => item.total_reservations),
                        backgroundColor: "#8e70d6",
                        borderRadius: 6
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    indexAxis: "y",
                    plugins: {
                        legend: {
                            display: false
                        }
                    },
                    scales: {
                        x: {
                            beginAtZero: true,
                            ticks: {
                                precision: 0
                            }
                        }
                    }
                }
            });

        } catch (error) {
            console.error("Gabim gjatë ngarkimit të statistikave:", error);
            alert("Nuk u arrit të ngarkohen statistikat. Kontrolloni lidhjen me serverin.");
        }

    });
})();
