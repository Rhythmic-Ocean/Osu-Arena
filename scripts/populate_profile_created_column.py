import discord
from supabase import create_async_client, AsyncClient
from load_env import ENV
from utils_v2.enums.tables import TableMiscellaneous
from utils_v2.enums.tables_internals import DiscordOsuColumn

intents = discord.Intents.default()
intents.members = True

client = discord.Client(intents=intents)
supabase: AsyncClient = None

TARGET_GUILD_ID = ENV.OSU_ARENA
BOT_TOKEN = ENV.DISCORD_TOKEN


@client.event
async def on_ready():
    await init_clients()
    datas = await get_ids()
    old_data = {
        data[
            "discord_id"
        ]: f"{data['osu_username']} : {data['created_at'] if data['created_at'] else 'NULL'}"
        for data in datas
    }
    ids_to_be_updated = [data["discord_id"] for data in datas]

    print(f"Successfully connected as {client.user}\n")

    guild = client.get_guild(TARGET_GUILD_ID)

    if guild:
        members = {m.id: m.joined_at for m in guild.members if m.joined_at}

        print(f"--- Join Dates for {guild.name} ---")
        for id in ids_to_be_updated:
            if id in members:
                formatted_date = members[id].isoformat()
                await (
                    supabase.table(TableMiscellaneous.DISCORD_OSU)
                    .update({DiscordOsuColumn.CREATED_AT: formatted_date})
                    .eq(DiscordOsuColumn.DISCORD_ID, id)
                    .execute()
                )
                print(f"Updated {old_data[id]} -> {formatted_date}")
            else:
                print(f"Unable to update for {old_data[id]}, not found in the server")

        print("-" * 40)
    else:
        print(
            "Could not find the server. Ensure the bot is invited and the ID is correct."
        )

    await client.close()


async def init_clients():
    global supabase
    if supabase is None:
        supabase = await create_async_client(ENV.SUPABASE_URL, ENV.SUPABASE_KEY)


async def get_ids():
    response = (
        await supabase.table(TableMiscellaneous.DISCORD_OSU)
        .select(
            f"{DiscordOsuColumn.DISCORD_ID}, {DiscordOsuColumn.OSU_USERNAME}, {DiscordOsuColumn.CREATED_AT}"
        )
        .or_(
            f"{DiscordOsuColumn.CREATED_AT}.is.null,{DiscordOsuColumn.CREATED_AT}.lt.2025-12-28T00:00:00+00:00"
        )
        .execute()
    )
    return response.data


if __name__ == "__main__":
    # Start the script
    client.run(BOT_TOKEN)
