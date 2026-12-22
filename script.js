document.addEventListener("DOMContentLoaded", function() {

    const search = document.getElementById("search");
    const cars = document.querySelectorAll(".car-card");

    search.addEventListener("input", function() {

        let value = search.value.toLowerCase();

        cars.forEach(function(car) {

            let name = car.innerText.toLowerCase();

            car.style.display = name.includes(value) ? "block" : "none";

        });

    });

});