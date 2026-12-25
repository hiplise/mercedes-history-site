document.addEventListener("DOMContentLoaded", function () {

    const search = document.getElementById("search");
    const carList = document.getElementById("car-list");

    let allCars = [];

    function renderCars(cars) {

        carList.innerHTML = "";

        if (cars.length === 0) {
            carList.innerHTML = "<p>Автомобили не найдены.</p>";
            return;
        }

        cars.forEach(function (car) {

            const card = document.createElement("div");
            card.className = "car-card";

            // Фотография из базы данных
            const img = document.createElement("img");

            if (car["Фото"]) {
                img.src = "/" + car["Фото"];
            } else {
                img.src = "images/no-photo.jpg";
            }

            img.alt = car["Название"];
            img.onerror = function () {
                this.style.display = "none";
            };

            card.appendChild(img);

            // Название
            const title = document.createElement("h2");
            title.textContent = car["Название"];
            card.appendChild(title);

            // Характеристики
            const details = [
                ["Год выпуска", car["Год выпуска"]],
                ["Двигатель", car["Двигатель"]],
                ["Объём", car["Объем"] + " л"],
                ["Топливо", car["Тип топлива"]],
                ["Мощность", car["Мощность"] + " л.с."]
            ];

            details.forEach(function (item) {

                const paragraph = document.createElement("p");
                const bold = document.createElement("b");

                bold.textContent = item[0] + ": ";

                paragraph.appendChild(bold);
                paragraph.appendChild(
                    document.createTextNode(item[1] ?? "")
                );

                card.appendChild(paragraph);
            });

            // Описание
            const description = document.createElement("p");
            description.textContent = car["Описание"] || "";
            card.appendChild(description);

            carList.appendChild(card);
        });
    }

    // Получение автомобилей из Access
    fetch("/api/cars")
        .then(function (response) {
            if (!response.ok) {
                throw new Error("Ошибка загрузки автомобилей");
            }

            return response.json();
        })
        .then(function (cars) {
            allCars = cars;
            renderCars(allCars);
        })
        .catch(function (error) {
            carList.textContent = "Не удалось загрузить автомобили.";
            console.error(error);
        });

    // Поиск
    if (search) {
        search.addEventListener("input", function () {

            const value = search.value.toLowerCase();

            const filteredCars = allCars.filter(function (car) {
                return car["Название"]
                    .toLowerCase()
                    .includes(value);
            });

            renderCars(filteredCars);
        });
    }

});
