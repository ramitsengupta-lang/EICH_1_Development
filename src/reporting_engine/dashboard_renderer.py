import os
from jinja2 import Environment, FileSystemLoader


class DashboardRenderer:
    """
    Renders the final HTML report from the reporting layer JSON.
    """

    def __init__(self, template_dir="templates"):
        self.env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=True
        )

    def render_report(self, report_data: dict, output_path: str):

        template = self.env.get_template("EICH_template.html")

        html_output = template.render(

            header=report_data.get("header", {}),

            governing_body=report_data.get("governing_body", {}),

            eich_score_summary=report_data.get("eich_score_summary", {}),

            key_managerial_persons=report_data.get("key_managerial_persons", []),

            associated_entities=report_data.get("associated_entities", []),

            relationship_map=report_data.get("relationship_map", []),

            institution_profile=report_data.get("institution_profile", {}),

            outcome_strength=report_data.get("outcome_strength", {}),

            quality_warnings=report_data.get("quality_warnings", []),

            banking_opportunity_indicators=report_data.get(
                "banking_opportunity_indicators", []
            ),

            institution_network=report_data.get("institution_network", []),

            report_accuracy=report_data.get("report_accuracy", {})

        )

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_output)

        return output_path


def render_dashboard(report_json, debug=False):
    """
    Wrapper used by eich_main.py to render the HTML dashboard report.
    """

    renderer = DashboardRenderer()

    header = report_json.get("header", {})

    institution_name = header.get("institution_name", "institution")

    safe_name = institution_name.replace(" ", "_")

    output_dir = "output/report"

    os.makedirs(output_dir, exist_ok=True)

    output_path = os.path.join(output_dir, f"EICH_{safe_name}.html")

    renderer.render_report(report_json, output_path)

    return output_path