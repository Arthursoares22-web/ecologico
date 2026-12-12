import os
import random

import discord
from discord import app_commands


TIPS = {
    "Água": (
        "Feche a torneira ao escovar os dentes e tente reduzir alguns minutos "
        "do banho. Se notar um vazamento, avise alguém ou providencie o "
        "conserto para evitar desperdício."
    ),
    "Energia": (
        "Apague as luzes ao sair e desligue aparelhos que não estiver usando. "
        "Durante o dia, aproveite a luz natural abrindo cortinas e persianas."
    ),
    "Lixo e reciclagem": (
        "Separe os recicláveis limpos e secos do lixo orgânico. "
        "Confira as regras da coleta seletiva da sua cidade, pois elas podem "
        "variar."
    ),
    "Dia a dia": (
        "Leve uma garrafa reutilizável e uma sacola retornável quando sair. "
        "Assim, você evita usar descartáveis sempre que possível."
    ),
    "Natureza": (
        "Cuide das áreas verdes e não deixe lixo em parques ou praias. "
        "Observe os animais à distância e não retire plantas do ambiente."
    ),
}

QUIZ_QUESTIONS = [
    {
        "question": "Qual atitude ajuda a economizar água?",
        "answers": [
            "Deixar a torneira aberta",
            "Tomar banhos mais curtos",
            "Lavar a calçada com mangueira",
        ],
        "correct": 1,
    },
    {
        "question": "Onde devemos descartar pilhas usadas?",
        "answers": ["No lixo comum", "Em pontos de coleta", "Na pia"],
        "correct": 1,
    },
    {
        "question": "Qual opção costuma gerar menos lixo?",
        "answers": [
            "Usar uma garrafa reutilizável",
            "Comprar várias garrafas descartáveis",
            "Usar copos descartáveis",
        ],
        "correct": 0,
    },
    {
        "question": "O que fazer ao sair de um cômodo?",
        "answers": [
            "Deixar a luz acesa",
            "Apagar a luz se ninguém estiver no local",
            "Ligar mais aparelhos",
        ],
        "correct": 1,
    },
    {
        "question": "Qual é uma forma correta de preparar recicláveis?",
        "answers": [
            "Separá-los limpos e secos",
            "Misturá-los com restos de comida",
            "Colocá-los todos no lixo orgânico",
        ],
        "correct": 0,
    },
]


class TipsSelect(discord.ui.Select):
    def __init__(self) -> None:
        options = [
            discord.SelectOption(label=category, value=category)
            for category in TIPS
        ]
        super().__init__(
            placeholder="Escolha um assunto para receber uma dica",
            min_values=1,
            max_values=1,
            options=options,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        category = self.values[0]
        await interaction.response.edit_message(
            content=f"**Dica sobre {category.lower()}:** {TIPS[category]}",
            view=None,
        )


class TipsView(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=180)
        self.add_item(TipsSelect())


class QuizView(discord.ui.View):
    def __init__(self, user_id: int) -> None:
        super().__init__(timeout=180)
        self.user_id = user_id
        self.questions = random.sample(QUIZ_QUESTIONS, len(QUIZ_QUESTIONS))
        self.question_index = 0
        self.score = 0
        self._show_question()

    async def interaction_check(
        self, interaction: discord.Interaction
    ) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "Esse quiz pertence a outra pessoa. "
                "Inicie o seu com /ecologia.",
                ephemeral=True,
            )
            return False
        return True

    def _show_question(self) -> None:
        question = self.questions[self.question_index]
        for index, answer in enumerate(question["answers"]):
            button = discord.ui.Button(
                label=answer,
                style=discord.ButtonStyle.primary,
                row=index,
            )
            button.callback = self._make_answer_callback(index)
            self.add_item(button)

    def _make_answer_callback(self, answer_index: int):
        async def answer_callback(interaction: discord.Interaction) -> None:
            question = self.questions[self.question_index]
            if answer_index == question["correct"]:
                self.score += 1
                result = "Acertou!"
            else:
                correct_answer = question["answers"][question["correct"]]
                result = f"Quase! A resposta certa era: **{correct_answer}**."

            self.question_index += 1
            if self.question_index == len(self.questions):
                self.stop()
                await interaction.response.edit_message(
                    content=(
                        f"{result}\n\nQuiz concluído! Você acertou "
                        f"**{self.score} de {len(self.questions)}** perguntas."
                    ),
                    view=None,
                )
                return

            self.clear_items()
            self._show_question()
            await interaction.response.edit_message(
                content=self._question_text(result),
                view=self,
            )

        return answer_callback

    def _question_text(self, feedback: str | None = None) -> str:
        question = self.questions[self.question_index]
        progress = self.question_index + 1
        prefix = f"{feedback}\n\n" if feedback else ""
        return (
            f"{prefix}**Pergunta {progress}/{len(self.questions)}**\n"
            f"{question['question']}\n"
            "Escolha uma resposta:"
        )


class EcoView(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=180)
        tips_button = discord.ui.Button(
            label="Quero dicas",
            style=discord.ButtonStyle.success,
        )
        tips_button.callback = self._show_tips
        self.add_item(tips_button)

        quiz_button = discord.ui.Button(
            label="Quero fazer um quiz",
            style=discord.ButtonStyle.primary,
        )
        quiz_button.callback = self._start_quiz
        self.add_item(quiz_button)

    async def _show_tips(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            "Qual assunto de meio ambiente você quer conhecer?",
            view=TipsView(),
            ephemeral=True,
        )

    async def _start_quiz(self, interaction: discord.Interaction) -> None:
        quiz = QuizView(interaction.user.id)
        await interaction.response.send_message(
            quiz._question_text(),
            view=quiz,
            ephemeral=True,
        )


class EcoBot(discord.Client):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self) -> None:
        await self.tree.sync()

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return

        await message.channel.send(
            "O que você quer para hoje: dicas de meio ambiente ou quiz?",
            view=EcoView(),
        )


bot = EcoBot()


@bot.tree.command(
    name="ecologia",
    description="Receba dicas ambientais ou faça um quiz.",
)
async def ecologia(interaction: discord.Interaction) -> None:
    await interaction.response.send_message(
        "Oi! O que você gostaria de fazer: receber dicas de meio ambiente "
        "ou jogar um quiz?",
        view=EcoView(),
        ephemeral=True,
    )

if __name__ == "__main__":
    token = os.getenv("DISCORD_TOKEN")
    bot.run(
