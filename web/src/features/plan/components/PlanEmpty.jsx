import { Link } from 'react-router-dom';
import { uk } from '@/shared/i18n/uk';
import { Button } from '@/shared/ui/Button';
import { Card } from '@/shared/ui/Card';
import { EmptyState } from '@/shared/ui/EmptyState';
import { CostWeightSlider } from './CostWeightSlider';

export function PlanEmpty({
  blockReason,
  isDepotMissing,
  isCalculating,
  onCalculate,
  costWeight,
  onCostWeightChange,
}) {
  return (
    <Card>
      <EmptyState
        title={uk.plan.emptyTitle}
        text={blockReason ?? uk.plan.emptyText}
        action={
          <>
            <CostWeightSlider
              value={costWeight}
              onChange={onCostWeightChange}
              disabled={isCalculating}
            />
            <Button
              variant="primary"
              onClick={onCalculate}
              disabled={Boolean(blockReason)}
              isLoading={isCalculating}
            >
              {isCalculating ? uk.plan.calculatingButton : uk.plan.calculate}
            </Button>
            {isDepotMissing ? <Link to="/couriers">{uk.plan.goToDepotSettings}</Link> : null}
          </>
        }
      />
    </Card>
  );
}
