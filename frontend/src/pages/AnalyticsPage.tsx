import { NotImplemented } from "../components/NotImplemented";
import { PageHeader } from "../components/PageHeader";

export function AnalyticsPage() {
  return (
    <>
      <PageHeader title="Analytics" description="Activity over time." />
      <NotImplemented
        summary="Charts of activity by hour and by pet will be built from stored events."
        waitingFor={["Stored events to count", "Backend: statistics endpoint"]}
      />
    </>
  );
}
