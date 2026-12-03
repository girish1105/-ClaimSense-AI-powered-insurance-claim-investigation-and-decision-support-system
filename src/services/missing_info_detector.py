class MissingInfoDetector:

    REQUIRED_DOCUMENTS = [
        "RC",
        "Driving License"
    ]

    def detect(self, claim):

        missing_items = []

        if not claim.policy_number:
            missing_items.append("Policy Number")

        if not claim.policy_valid_until:
            missing_items.append("Policy Validity")

        if not claim.incident_date:
            missing_items.append("Incident Date")

        if claim.vehicle_age is None:
            missing_items.append("Vehicle Age")

        if claim.repair_estimate is None:
            missing_items.append("Repair Estimate")

        for document in self.REQUIRED_DOCUMENTS:

            if document not in claim.documents_submitted:
                missing_items.append(
                    f"Document: {document}"
                )

        return missing_items