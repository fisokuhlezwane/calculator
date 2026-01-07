from datetime import datetime, timedelta

class DebtCalculator:
    def calculate_debt_timeline(self, debts, monthly_payment):
        """Calculate debt-free timeline"""
        try:
            debts_copy = [debt.copy() for debt in debts]
            total_months = 0
            total_interest = 0
            
            while any(debt['balance'] > 0 for debt in debts_copy) and total_months < 600:
                # Calculate interest
                for debt in debts_copy:
                    if debt['balance'] > 0:
                        monthly_interest = debt['balance'] * (debt['interest_rate'] / 100 / 12)
                        debt['balance'] += monthly_interest
                        total_interest += monthly_interest
                
                # Apply payment
                remaining_payment = monthly_payment
                for debt in debts_copy:
                    if debt['balance'] > 0 and remaining_payment > 0:
                        payment = min(debt['balance'], remaining_payment)
                        debt['balance'] -= payment
                        remaining_payment -= payment
                
                total_months += 1
            
            completion_date = (datetime.now() + timedelta(days=30*total_months)).strftime('%Y-%m-%d')
            
            return {
                'success': True,
                'total_months': total_months,
                'total_interest': total_interest,
                'completion_date': completion_date
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}