const kutu = document.getElementById("kutu");
const liste = document.getElementById("liste");

document.getElementById("form").addEventListener("submit", (olay) => {
  olay.preventDefault();
  const yorum = kutu.value;
  const satir = document.createElement("p");
  satir.textContent = yorum; // düz metin yazar, HTML olarak yorumlamaz
  liste.append(satir);
  kutu.value = "";
});
