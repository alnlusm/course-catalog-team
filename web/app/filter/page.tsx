import ElectiveFilter from "@/components/ElectiveFilter";

export default function FilterPage() {
  return (
    <section className="max-w-2xl">
      <h1 className="mb-4 font-serif text-3xl text-ink">Course filter</h1>
      <ElectiveFilter />
    </section>
  );
}
