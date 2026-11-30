import logo from "./assets/huacalle-logo.png";

export default function SchoolLogo({ prominent = false }) {
  return (
    <img
      src={logo}
      alt="Escudo del colegio CNA Huacalle"
      className={prominent
        ? "mx-auto mb-4 size-32 object-contain drop-shadow-[0_0_15px_rgba(56,189,248,0.28)] sm:size-36"
        : "size-12 shrink-0 object-contain drop-shadow-md sm:size-14"}
    />
  );
}
