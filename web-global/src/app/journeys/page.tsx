const PATHS = [
  { title: 'Owner path', steps: ['Enter a role and region first', 'Create a project', 'Compare orientations only from saved runs', 'Use the contract price the user enters'] },
  { title: 'Operations path', steps: ['Wait for measured data before a performance ratio', 'Mark missing samples and do not interpolate', 'Show only connected maintenance records'] },
];

export default function JourneysPage() {
  return (
    <main className="mx-auto max-w-3xl px-6 py-10">
      <h1 className="text-2xl font-semibold">Demo paths</h1>
      <p className="mt-3 text-sm leading-6">These are walkthrough steps, not records of real people. Figures stay under review and are not prefilled.</p>
      <div className="mt-6 space-y-4">
        {PATHS.map((path) => (
          <section key={path.title}>
            <h2 className="font-medium">{path.title}</h2>
            <ol className="mt-2 list-decimal pl-5 text-sm">
              {path.steps.map((step) => <li key={step}>{step}</li>)}
            </ol>
          </section>
        ))}
      </div>
    </main>
  );
}
